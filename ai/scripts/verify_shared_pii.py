"""Verify shared DE PII cases through the Data Science PII Gate."""

import argparse
import json
import sys
from pathlib import Path

from rasid_ai.shared_pii import SharedPii
from rasid_ai.errors import ServiceError
from rasid_ai.pii_gate import scrub_text



def verify_case(case, scrubber):
    """Validate a shared fixture without exposing its contents."""
    if type(case) is not dict:
        return False

    expected_failure = case.get("expectFailure", False)

    if type(expected_failure) is not bool:
        return False

    if type(case.get("input")) is not str:
        return False

    if type(case.get("expected")) is not str:
        return False

    try:
        actual = scrub_text(case["input"], scrubber)
    except ServiceError as exc:
        return expected_failure and exc.code == "pii_scrub_failed"
    except Exception:
        return False

    if expected_failure:
        return False

    return actual == case["expected"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--contracts", type=Path, required=True)
    args = parser.parse_args()

    shared_pii = SharedPii(args.contracts / "patterns.json")
    cases = json.loads(
        (args.contracts / "cases.json").read_text(encoding="utf-8")
    )

    if not isinstance(cases, list) or not cases:
        raise RuntimeError("Shared PII cases must be a non-empty list.")

    passed = 0
    failed = 0

    print("Shared PII version:", shared_pii.version)
    print("Shared PII cases:", len(cases))

    for index, case in enumerate(cases, 1):
        if verify_case(case, shared_pii.scrub):
            passed += 1
            print(f"PASS case {index}")
        else:
            failed += 1
            print(f"FAIL case {index}")

    print("\n=== Shared PII Integration Summary ===")
    print("Total:", len(cases))
    print("Passed:", passed)
    print("Failed:", failed)

    if failed:
        return 1

    print("SHARED PII INTEGRATION PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
