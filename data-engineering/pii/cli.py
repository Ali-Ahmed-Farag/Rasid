"""`pii-cases --json [--patterns PATH] [--cases PATH]` — BD-91 reference CLI.

Contract (Master Spec v1.2.2 §3.9 BD-91):
- Python 3.11+, standard library only, no network, no API keys, deterministic.
- stdout (with `--json`): exactly one JSON object
  `{ patternsVersion, total, passed, failed, results: [ { id, actual, pass } ] }`
  in cases.json order; printed in full also when some cases fail (exit 1).
- stderr: diagnostics without input or output text.
- exit 0 = all cases passed; 1 = at least one case failed;
  2 = usage / file / JSON / schema error with stdout empty.

`--json` is mandatory (it is not bracketed in the command syntax).
Default paths are NOT defined in Spec v1.2.2; this reference uses the
current local DE working location
`data-engineering/contracts/pii/patterns.json` / `cases.json` relative to the
current working directory — recorded as an open question for Backend 1/2.
The previously proposed architectural path was
`data-platform/contracts/pii/`; the final shared repository layout remains
pending TD-AI-02.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from .engine import ScrubFailedError, scrub
from .loader import Case, ContractError, PatternSet, load_cases, load_patterns

PROVISIONAL_DEFAULT_DIR = Path("data-engineering") / "contracts" / "pii"
USAGE = "usage: pii-cases --json [--patterns PATH] [--cases PATH]"


def _fail(message: str) -> int:
    print(message, file=sys.stderr)
    return 2


def parse_args(argv: list[str]) -> tuple[str, str] | None:
    """Return (patterns_path, cases_path) or None on a usage error."""
    args = argv[1:]
    if not args:
        print(USAGE, file=sys.stderr)
        return None
    has_json = False
    patterns: str | None = None
    cases: str | None = None
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--json":
            has_json = True
            i += 1
        elif arg in ("--patterns", "--cases"):
            if i + 1 >= len(args):
                print(f"{USAGE}\nmissing value for {arg}", file=sys.stderr)
                return None
            value = args[i + 1]
            if arg == "--patterns":
                if patterns is not None:
                    print("duplicate --patterns", file=sys.stderr)
                    return None
                patterns = value
            else:
                if cases is not None:
                    print("duplicate --cases", file=sys.stderr)
                    return None
                cases = value
            i += 2
        elif arg.startswith("--patterns=") or arg.startswith("--cases="):
            name, _, value = arg.partition("=")
            if not value:
                print(f"{USAGE}\nmissing value for {name}", file=sys.stderr)
                return None
            if name == "--patterns":
                if patterns is not None:
                    print("duplicate --patterns", file=sys.stderr)
                    return None
                patterns = value
            else:
                if cases is not None:
                    print("duplicate --cases", file=sys.stderr)
                    return None
                cases = value
            i += 1
        else:
            print(f"{USAGE}\nunknown argument: {arg}", file=sys.stderr)
            return None
    if not has_json:
        print(f"{USAGE}\n--json is required", file=sys.stderr)
        return None
    patterns = patterns or str(PROVISIONAL_DEFAULT_DIR / "patterns.json")
    cases = cases or str(PROVISIONAL_DEFAULT_DIR / "cases.json")
    return patterns, cases


def run(patterns_path: str, cases_path: str) -> tuple[dict, int]:
    """Load, scrub every case, build the BD-91 JSON object and exit code."""
    pattern_set: PatternSet = load_patterns(patterns_path)
    cases: list[Case] = load_cases(
        cases_path, frozenset(p.id for p in pattern_set.patterns)
    )
    results: list[dict] = []
    passed = 0
    for case in cases:
        if case.expect_failure:
            # Passes ONLY on the canonical ScrubFailedError. The reported
            # ``actual`` is the content-free canonical failure string
            # (pattern id only, never input text). A successful scrub is
            # a FAILED case (exit 1); any other exception propagates and
            # fails the run — it never satisfies the expectation.
            try:
                actual = scrub(case.input, pattern_set)
            except ScrubFailedError as exc:
                passed += 1
                results.append({"id": case.id, "actual": str(exc), "pass": True})
                continue
            results.append({"id": case.id, "actual": actual, "pass": False})
            continue
        try:
            actual = scrub(case.input, pattern_set)
        except ScrubFailedError as exc:
            # BD-93 runtime: fail closed; diagnostic carries no input text.
            raise ContractError(str(exc)) from None
        ok = actual == case.expected  # BD-91: literal comparison
        if ok:
            passed += 1
        results.append({"id": case.id, "actual": actual, "pass": ok})
    payload = {
        "patternsVersion": pattern_set.version,
        "total": len(cases),
        "passed": passed,
        "failed": len(cases) - passed,
        "results": results,
    }
    return payload, (0 if payload["failed"] == 0 else 1)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError, ValueError):
            pass
    parsed = parse_args(argv)
    if parsed is None:
        return 2
    try:
        payload, code = run(parsed[0], parsed[1])
    except ContractError as exc:
        return _fail(exc.message)
    except Exception as exc:  # unexpected: no values, no input text
        return _fail(f"internal error: {type(exc).__name__}")
    json.dump(payload, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")
    return code


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
