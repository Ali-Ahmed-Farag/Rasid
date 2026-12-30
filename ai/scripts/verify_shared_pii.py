"""Verify shared DE PII cases through the Data Science PII Gate."""

import argparse
import json
import sys
from pathlib import Path

from rasid_ai.shared_pii import SharedPii
from rasid_ai.pii_gate import scrub_text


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

    for case in cases:
        case_id = case["id"]

        try:
            actual = scrub_text(
                case["input"],
                shared_pii.scrub,
            )

            if actual != case["expected"]:
                failed += 1
                print(f"FAIL {case_id}: output mismatch")
                continue

        except Exception:
            failed += 1
            print(f"FAIL {case_id}: integration error")
            continue

        passed += 1
        print(f"PASS {case_id}")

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
