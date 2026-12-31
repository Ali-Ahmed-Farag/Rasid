"""Detection engine: normalization + offset map + BD-90 overlap policy.

Contract (Master Spec v1.2.2):
- Detection runs on the NORMALIZED text; replacement is applied to the
  ORIGINAL text through the mandatory offset map (§12.1).
- BD-90: gather all matches from all patterns; sort by start ascending,
  then length descending, then pattern-file order; merge any two matches
  that share at least one character (transitively); adjacent spans stay
  separate; the merged placeholder is the placeholder of the FIRST match
  in that order; map each merged span to original offsets (first matched
  char .. last matched char + 1), so diacritics/tatweel inside the span go
  with it and anything after the last matched char is preserved.
- BD-93: a zero-length match at runtime raises ScrubFailedError (fail
  closed), never a silent skip.
- Partial Redaction Guard (DE-T-050, approved 2026-12-20): after the BD-90
  merge, a span produced by one of GUARDED_PATTERN_IDS must be followed by
  an approved delimiter or the end of the text; otherwise a scrub failure
  is raised instead of emitting a span that leaves part of the sensitive
  value in clear.
- UTF-16 semantics: detection runs on the UTF-16 code-unit view of the
  normalized text (.NET string semantics), while the output is rebuilt from
  the original text through the offset map.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .loader import Pattern, PatternSet
from .normalize import normalize_with_map, to_utf16_view

# Partial Redaction Guard scope (fixed by the approved decision).
GUARDED_PATTERN_IDS: frozenset[str] = frozenset(
    {
        "token_labeled",
        "password_labeled",
        "session_labeled",
        "secret_labeled",
        "id_labeled",
        "account_labeled",
        "card_labeled",
    }
)

# Approved delimiters after a guarded span (plus end of input).
# "Newline" covers both "\n" and "\r" (CRLF line endings).
ALLOWED_DELIMITERS: frozenset[str] = frozenset(
    " \t\u00a0\n\r\u060c.;:!\u061f,?"
)


class ScrubFailedError(Exception):
    """Fail-closed scrub failure (equivalent of ScrubFailedException).

    Raised for a runtime zero-length match (BD-93) or a Partial Redaction
    Guard failure (a guarded merged span followed by a non-delimiter).
    """

    def __init__(self, pattern_id: str) -> None:
        self.pattern_id = pattern_id
        super().__init__(f"scrub_failed: {pattern_id}")


@dataclass(frozen=True)
class RawMatch:
    start: int
    end: int
    order: int          # pattern index in patterns.json (file order)
    replacement: str
    pattern_id: str


def find_raw_matches(normalized: str, patterns: tuple[Pattern, ...]) -> list[RawMatch]:
    """All matches on the normalized text, in contract sort order."""
    found: list[RawMatch] = []
    for order, pattern in enumerate(patterns):
        for m in pattern.compiled.finditer(normalized):
            if m.end() == m.start():
                # BD-93: load validation should prevent this; fail closed.
                raise ScrubFailedError(pattern.id)
            found.append(
                RawMatch(m.start(), m.end(), order, pattern.replacement, pattern.id)
            )
    found.sort(key=lambda r: (r.start, -(r.end - r.start), r.order))
    return found


@dataclass(frozen=True)
class Span:
    start: int          # normalized start
    end: int            # normalized end (exclusive)
    replacement: str
    # Guard bookkeeping: every guarded pattern id that contributed a match to
    # this merged span. It is never dropped when another match extends the
    # span (review 2026-12-21: a lost contributor hid a partial disclosure).
    # compare=False keeps the historical Span(a, b, repl) equality.
    guard_ids: frozenset[str] = field(default_factory=frozenset, compare=False)
    # Phone Numeric-Fragment Guard bookkeeping (DS-15): every ``phone_*``
    # pattern id that contributed a match to this merged span, OR-preserved
    # across merges exactly like guard_ids. compare=False keeps equality.
    phone_ids: frozenset[str] = field(default_factory=frozenset, compare=False)


def merge_matches(matches: list[RawMatch]) -> list[Span]:
    """BD-90 merge: intersecting spans combine transitively; adjacent stay apart."""
    spans: list[Span] = []
    for m in matches:
        guarded = (
            frozenset({m.pattern_id})
            if m.pattern_id in GUARDED_PATTERN_IDS
            else frozenset()
        )
        phone = (
            frozenset({m.pattern_id}) if m.pattern_id.startswith("phone_") else frozenset()
        )
        if spans and m.start < spans[-1].end:  # shares >= 1 character
            prev = spans[-1]
            # Whether m extends, equals or sits inside prev.end, its guarded
            # and phone identities must be kept: never lose a contributor.
            spans[-1] = Span(
                prev.start,
                max(prev.end, m.end),
                prev.replacement,
                prev.guard_ids | guarded,
                prev.phone_ids | phone,
            )
        else:
            spans.append(Span(m.start, m.end, m.replacement, guarded, phone))
    return spans


def check_no_partial_redaction(span: Span, text: str) -> None:
    """Partial Redaction Guard on one merged span.

    If any guarded pattern contributed to the span, the character immediately
    after the span's end (on the normalized UTF-16 view) must be an approved
    delimiter or the end of the text. Anything else means a sensitive value
    could continue past the redaction, so the scrub fails closed. The error
    id is the first guard id alphabetically (deterministic).
    """
    if not span.guard_ids:
        return
    if span.end < len(text) and text[span.end] not in ALLOWED_DELIMITERS:
        raise ScrubFailedError(sorted(span.guard_ids)[0])


def check_phone_numeric_fragment(spans: list[Span], text: str) -> None:
    """Phone Numeric-Fragment Guard (DS-15) over all merged spans.

    For every merged span with a ``phone_*`` contributor, the character
    immediately before and after the span (normalized UTF-16 view) must
    not be an ASCII digit belonging to no *other* phone-contributing
    span — an uncovered neighboring digit means the phone match is only
    a fragment of a longer numeric sequence (e.g. the tail of a
    14-digit National ID ``29901011234567`` matching ``01…``), and
    redacting it would leak the remaining digits. Two complete adjacent
    phone matches are allowed: each boundary digit belongs to the other
    phone-contributing span. Fail-closed via the canonical
    ``ScrubFailedError`` (deterministic first contributing phone id).
    """

    phone_spans = [span for span in spans if span.phone_ids]
    for span in phone_spans:
        for pos in (span.start - 1, span.end):
            if 0 <= pos < len(text) and text[pos] in "0123456789":
                covered = any(
                    other is not span and other.start <= pos < other.end
                    for other in phone_spans
                )
                if not covered:
                    raise ScrubFailedError(sorted(span.phone_ids)[0])


def map_span_to_original(span: Span, origins: list[int]) -> tuple[int, int]:
    """BD-90(5): original span = first matched char .. last matched char + 1.

    `origins` is non-decreasing (two UTF-16 units can share one astral
    original character), so a span ending mid surrogate pair still maps to
    the whole original character.
    """
    return origins[span.start], origins[span.end - 1] + 1


def scrub(text: str, pattern_set: PatternSet) -> str:
    """Redact `text`; returns the original text with spans replaced."""
    normalized, origins = normalize_with_map(text)
    # .NET semantics for bounded quantifiers: count UTF-16 code units.
    view, view_origins = to_utf16_view(normalized, origins)
    matches = find_raw_matches(view, pattern_set.patterns)
    spans = merge_matches(matches)
    check_phone_numeric_fragment(spans, view)
    out: list[str] = []
    cursor = 0
    for span in spans:
        check_no_partial_redaction(span, view)
        orig_start, orig_end = map_span_to_original(span, view_origins)
        if orig_start < cursor:  # defensive: origins are non-decreasing
            raise ScrubFailedError("span_overlap")
        out.append(text[cursor:orig_start])
        out.append(span.replacement)
        cursor = orig_end
    out.append(text[cursor:])
    return "".join(out)
