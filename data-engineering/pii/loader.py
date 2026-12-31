"""Load and validate the shared PII contract files (patterns.json / cases.json).

Schema sources (Master Spec v1.2.2):
- §12.1 L698: `patterns.json` = `{ version, normalization[], patterns[{ id,
  regex, replacement }] }`, no `flags`; the loader verifies the normalization
  list is the three steps in the same order and that every `replacement` is
  from the allowed placeholder list, failing otherwise.
- §12.1 L698: `cases.json` = `{ id, input, expected, patternIds }` per case;
  comparison of `actual` with `expected` is literal (BD-91 parity).
- BD-93: a pattern that matches the empty string fails the load with a
  message containing the pattern id only.

DE-reference load strictness (recorded as questions for Backend 1):
- unknown/missing keys are rejected (fail-closed schema),
- `patterns` must be non-empty, `cases` must be non-empty,
- pattern `id` values must be unique, case `id` values must be unique,
- `patternIds` entries must reference existing pattern ids.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from .dialect import DialectError, RegexSyntaxError, validate_pattern_regex
from .normalize import NORMALIZATION_ORDER

ALLOWED_PLACEHOLDERS: tuple[str, ...] = (
    "[EMAIL]",
    "[PHONE]",
    "[ID]",
    "[ACCOUNT]",
    "[CARD]",
    "[ADDRESS]",
    "[TOKEN]",
    "[SECRET]",
)

_FILE_KEYS = frozenset({"version", "normalization", "patterns"})
_PATTERN_KEYS = frozenset({"id", "regex", "replacement"})
_CASE_KEYS = frozenset({"id", "input", "expected", "patternIds"})


class ContractError(Exception):
    """Usage / file / JSON / schema error -> CLI exit 2, stdout empty."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ZeroLengthPatternError(ContractError):
    """BD-93: pattern matches the empty string; message = id only."""

    def __init__(self, pattern_id: str) -> None:
        self.pattern_id = pattern_id
        super().__init__(pattern_id)


@dataclass(frozen=True)
class Pattern:
    id: str
    regex: str
    compiled: re.Pattern[str]
    replacement: str


@dataclass(frozen=True)
class PatternSet:
    version: str
    patterns: tuple[Pattern, ...]


@dataclass(frozen=True)
class Case:
    id: str
    input: str
    expected: str
    pattern_ids: tuple[str, ...]
    # DS-15: when True the case passes ONLY when the canonical
    # ScrubFailedError occurs; ``expected`` is then ignored by runners
    # (kept as a string for schema compatibility). Default False keeps
    # every pre-existing case byte-compatible.
    expect_failure: bool = False


def _read_json(path: Path, label: str) -> object:
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        raise ContractError(f"{label} file not found: {path}") from None
    except OSError as exc:
        raise ContractError(f"{label} file unreadable: {path} ({exc.strerror})") from None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ContractError(f"{label} file is not valid UTF-8: {path}") from None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ContractError(f"{label} file is not valid JSON: {path} (line {exc.lineno})") from None


def _require_keys(obj: object, keys: frozenset[str], label: str) -> dict:
    if not isinstance(obj, dict):
        raise ContractError(f"{label}: expected an object")
    got = frozenset(obj)
    missing = sorted(keys - got)
    unknown = sorted(got - keys)
    if missing:
        raise ContractError(f"{label}: missing key(s): {', '.join(missing)}")
    if unknown:
        raise ContractError(f"{label}: unknown key(s): {', '.join(unknown)}")
    return obj


def load_patterns(path: str | Path) -> PatternSet:
    """Load and validate patterns.json; fail closed on any deviation."""
    p = Path(path)
    doc = _read_json(p, "patterns")
    root = _require_keys(doc, _FILE_KEYS, "patterns.json")

    version = root["version"]
    if not isinstance(version, str) or not version.strip():
        raise ContractError("patterns.json: version must be a non-empty string")

    norm = root["normalization"]
    if not isinstance(norm, list) or tuple(norm) != NORMALIZATION_ORDER:
        raise ContractError(
            "patterns.json: normalization must be exactly "
            + " -> ".join(NORMALIZATION_ORDER)
        )

    raw_patterns = root["patterns"]
    if not isinstance(raw_patterns, list) or not raw_patterns:
        raise ContractError("patterns.json: patterns must be a non-empty array")

    patterns: list[Pattern] = []
    seen: set[str] = set()
    for idx, item in enumerate(raw_patterns):
        label = f"patterns[{idx}]"
        obj = _require_keys(item, _PATTERN_KEYS, label)
        pid = obj["id"]
        regex = obj["regex"]
        replacement = obj["replacement"]
        if not isinstance(pid, str) or not pid.strip():
            raise ContractError(f"{label}: id must be a non-empty string")
        if pid in seen:
            raise ContractError(f"{label}: duplicate id: {pid}")
        seen.add(pid)
        if not isinstance(regex, str) or not regex:
            raise ContractError(f"{pid}: regex must be a non-empty string")
        if replacement not in ALLOWED_PLACEHOLDERS:
            raise ContractError(
                f"{pid}: replacement must be one of the allowed placeholders"
            )
        try:
            validate_pattern_regex(pid, regex)
        except DialectError as exc:
            raise ContractError(str(exc)) from None
        except RegexSyntaxError as exc:
            raise ContractError(str(exc)) from None
        compiled = re.compile(regex)
        # BD-93: reject any pattern that can match the empty string
        if compiled.search("") is not None:
            raise ZeroLengthPatternError(pid)
        patterns.append(Pattern(pid, regex, compiled, replacement))

    return PatternSet(version=version, patterns=tuple(patterns))


def load_cases(path: str | Path, known_ids: frozenset[str]) -> list[Case]:
    """Load and validate cases.json against the loaded pattern ids."""
    p = Path(path)
    doc = _read_json(p, "cases")
    if not isinstance(doc, list) or not doc:
        raise ContractError("cases.json: expected a non-empty array")

    cases: list[Case] = []
    seen: set[str] = set()
    for idx, item in enumerate(doc):
        label = f"cases[{idx}]"
        if type(item) is not dict:
            raise ContractError(f"{label}: expected an object")
        keys = set(item)
        missing = sorted(_CASE_KEYS - keys)
        if missing:
            raise ContractError(f"{label}: missing key(s): {', '.join(missing)}")
        unknown = sorted(keys - (_CASE_KEYS | {"expectFailure"}))
        if unknown:
            raise ContractError(f"{label}: unknown key(s): {', '.join(unknown)}")
        case_id = obj_id(item, label)
        if case_id in seen:
            raise ContractError(f"{label}: duplicate id: {case_id}")
        seen.add(case_id)
        input_text = item["input"]
        expected = item["expected"]
        pattern_ids = item["patternIds"]
        expect_failure = item.get("expectFailure", False)
        if type(expect_failure) is not bool:
            raise ContractError(f"{case_id}: expectFailure must be a boolean")
        if not isinstance(input_text, str):
            raise ContractError(f"{case_id}: input must be a string")
        if not isinstance(expected, str):
            raise ContractError(f"{case_id}: expected must be a string")
        if not isinstance(pattern_ids, list) or not all(
            isinstance(x, str) for x in pattern_ids
        ):
            raise ContractError(f"{case_id}: patternIds must be an array of strings")
        for ref in pattern_ids:
            if ref not in known_ids:
                raise ContractError(f"{case_id}: unknown patternIds entry: {ref}")
        cases.append(
            Case(case_id, input_text, expected, tuple(pattern_ids), expect_failure)
        )

    return cases


def obj_id(obj: dict, label: str) -> str:
    """Validate the `id` field of a case object."""
    value = obj["id"]
    if not isinstance(value, str) or not value.strip():
        raise ContractError(f"{label}: id must be a non-empty string")
    return value
