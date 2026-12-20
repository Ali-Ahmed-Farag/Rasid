r"""Static validation that every pattern stays inside the shared regex dialect.

Master Spec v1.2.2 §12.1: patterns must give the same result on Python `re`
and .NET `RegexOptions.NonBacktracking`. Forbidden (source list): lookahead /
lookbehind, backreferences, atomic groups, possessive quantifiers,
conditionals, balancing groups, Python-style named groups, `(?...)` flags
other than the bare `(?i)`, `\p{...}`, `\Z`, `$` and `\b` on multiline text,
and `\d` / `\s` / `\w` (use explicit ranges).

Fail-closed interpretation recorded for the handoff:
- `$`, `\b` and `\B` are rejected anywhere (case inputs include multiline
  text, so no `$`/`\b` usage can be safe).
- `\D`, `\S`, `\W` are rejected with the same shorthand classes.
- `\P{...}` is rejected with `\p{...}`.
- Any `(?<...` is rejected (lookbehind, .NET named group, balancing group).
- Possessive quantifiers are rejected (a quantifier token followed by `+`).
- A bare `(?i)` is accepted only at the very beginning of the pattern.
- `(?#...)` comment groups are rejected (not supported by .NET Regex).

Error messages carry the pattern id and the construct category only; the
regex text itself is never echoed (BD-91: diagnostics without input/output
text, BD-93: load failure message contains the id only).
"""

from __future__ import annotations

import re

FORBIDDEN_ESCAPES: dict[str, str] = {
    "d": "shorthand class \\d",
    "s": "shorthand class \\s",
    "w": "shorthand class \\w",
    "D": "shorthand class \\D",
    "S": "shorthand class \\S",
    "W": "shorthand class \\W",
    "p": "Unicode class \\p{...}",
    "P": "Unicode class \\P{...}",
    "Z": "end anchor \\Z",
    "b": "word boundary \\b",
    "B": "non-boundary \\B",
    "k": "named backreference \\k",
}


class DialectError(Exception):
    """A pattern uses a construct outside the common dialect subset."""

    def __init__(self, pattern_id: str, construct: str) -> None:
        self.pattern_id = pattern_id
        self.construct = construct
        super().__init__(f"{pattern_id}: forbidden construct {construct}")


class RegexSyntaxError(Exception):
    """The pattern does not compile with Python `re`."""

    def __init__(self, pattern_id: str) -> None:
        self.pattern_id = pattern_id
        super().__init__(f"{pattern_id}: invalid regular expression")


_QUANTIFIER_PRECEDING_POSSESSIVE = frozenset("*?+}")


def validate_pattern_regex(pattern_id: str, regex: str) -> None:
    """Raise DialectError / RegexSyntaxError for a forbidden construct."""
    _scan(pattern_id, regex)
    try:
        re.compile(regex)
    except re.error as exc:  # message may quote the pattern: do not propagate
        raise RegexSyntaxError(pattern_id) from exc


def _scan(pattern_id: str, regex: str) -> None:
    i = 0
    n = len(regex)
    in_class = False
    prev = ""          # last significant (non-escaped, outside-class) char
    prev_escaped = False
    while i < n:
        ch = regex[i]
        if ch == "\\":
            if i + 1 >= n:
                raise DialectError(pattern_id, "trailing backslash")
            nxt = regex[i + 1]
            if nxt.isdigit() and nxt != "0":
                raise DialectError(pattern_id, "backreference")
            construct = FORBIDDEN_ESCAPES.get(nxt)
            if construct is not None:
                raise DialectError(pattern_id, construct)
            prev = nxt
            prev_escaped = True
            i += 2
            continue
        if in_class:
            if ch == "]":
                in_class = False
                prev = ""
                prev_escaped = False
            i += 1
            continue
        if ch == "[":
            in_class = True
            i += 1
            continue
        if ch == "(" and i + 1 < n and regex[i + 1] == "?":
            _validate_group(pattern_id, regex, i)
            # validation passed: only `(?:` or a leading `(?i)` remain
            j = i + 2
            if regex[j : j + 1] == ":":
                i = j + 1
            else:  # leading `(?i)`: skip to the closing paren
                close = regex.find(")", j)
                i = n if close == -1 else close + 1
            prev = ""
            prev_escaped = False
            continue
        if ch == "$":
            raise DialectError(pattern_id, "end anchor $ (multiline-unsafe)")
        if ch == "+" and prev in _QUANTIFIER_PRECEDING_POSSESSIVE and not prev_escaped:
            raise DialectError(pattern_id, "possessive quantifier")
        if ch in _QUANTIFIER_PRECEDING_POSSESSIVE:
            # quantifier token; a following unescaped '+' would be possessive
            prev = ch
            prev_escaped = False
            i += 1
            continue
        prev = ch
        prev_escaped = False
        i += 1


def _validate_group(pattern_id: str, regex: str, start: int) -> None:
    """Validate the `(?...)` construct beginning at index `start`."""
    rest = regex[start + 2 :]
    if rest.startswith("=") or rest.startswith("!"):
        raise DialectError(pattern_id, "lookahead")
    if rest.startswith("<"):
        raise DialectError(pattern_id, "lookbehind / named or balancing group")
    if rest.startswith(">"):
        raise DialectError(pattern_id, "atomic group")
    if rest.startswith("("):
        raise DialectError(pattern_id, "conditional group")
    if rest.startswith("P"):
        raise DialectError(pattern_id, "Python named group or backreference")
    if rest.startswith("'"):
        raise DialectError(pattern_id, "named group")
    if rest.startswith(":"):
        return  # non-capturing group: allowed
    if rest.startswith("#"):
        raise DialectError(pattern_id, "comment group (?#...)")
    if rest.startswith(")"):
        raise DialectError(pattern_id, "empty group construct")
    # inline flags: only a bare leading `(?i)` is permitted
    flag_end = rest.find(")")
    if flag_end == -1:
        raise DialectError(pattern_id, "malformed group construct")
    flags = rest[:flag_end]
    if flags != "i":
        raise DialectError(pattern_id, f"inline flags (?{flags}) — only (?i) allowed")
    if start != 0:
        raise DialectError(
            pattern_id, "inline flags (?i) — only a leading (?i) is allowed"
        )
