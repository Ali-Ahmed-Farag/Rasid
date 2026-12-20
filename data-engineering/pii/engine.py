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
"""

from __future__ import annotations

from dataclasses import dataclass

from .loader import Pattern, PatternSet
from .normalize import normalize_with_map


class ScrubFailedError(Exception):
    """Runtime zero-length match (BD-93 equivalent of ScrubFailedException)."""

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


def merge_matches(matches: list[RawMatch]) -> list[Span]:
    """BD-90 merge: intersecting spans combine transitively; adjacent stay apart."""
    spans: list[Span] = []
    for m in matches:
        if spans and m.start < spans[-1].end:  # shares >= 1 character
            prev = spans[-1]
            if m.end > prev.end:
                spans[-1] = Span(prev.start, m.end, prev.replacement)
            # else: keep the first placeholder / span (already recorded)
        else:
            spans.append(Span(m.start, m.end, m.replacement))
    return spans


def map_span_to_original(span: Span, origins: list[int]) -> tuple[int, int]:
    """BD-90(5): original span = first matched char .. last matched char + 1."""
    return origins[span.start], origins[span.end - 1] + 1


def scrub(text: str, pattern_set: PatternSet) -> str:
    """Redact `text`; returns the original text with spans replaced."""
    normalized, origins = normalize_with_map(text)
    matches = find_raw_matches(normalized, pattern_set.patterns)
    spans = merge_matches(matches)
    out: list[str] = []
    cursor = 0
    for span in spans:
        orig_start, orig_end = map_span_to_original(span, origins)
        if orig_start < cursor:  # defensive: origins are strictly increasing
            raise ScrubFailedError("span_overlap")
        out.append(text[cursor:orig_start])
        out.append(span.replacement)
        cursor = orig_end
    out.append(text[cursor:])
    return "".join(out)
