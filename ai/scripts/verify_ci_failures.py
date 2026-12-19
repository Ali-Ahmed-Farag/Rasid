"""Prove selected regression tests detect deliberately invalid test doubles."""

import io
import sys
import unittest
from ipaddress import ip_address
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))


def run_case(test_id, target, replacement):
    def run():
        suite = unittest.defaultTestLoader.loadTestsFromName(test_id)
        return unittest.TextTestRunner(stream=io.StringIO()).run(suite)

    baseline = run()
    if (
        baseline.testsRun != 1 or not baseline.wasSuccessful()
        or baseline.skipped
    ):
        raise RuntimeError(
            "Baseline regression test did not pass: " + test_id
        )

    with patch(target, new=replacement):
        negative = run()

    if (
        negative.testsRun != 1 or len(negative.failures) != 1
        or negative.errors or negative.skipped
    ):
        raise RuntimeError(
            "Expected assertion failure was not observed: " + test_id
        )

    restored = run()
    if (
        restored.testsRun != 1 or not restored.wasSuccessful()
        or restored.skipped
    ):
        raise RuntimeError(
            "Restored regression test did not pass: " + test_id
        )

    print(
        "PASS: baseline / expected assertion failure / restored: "
        + test_id
    )


def main():
    run_case(
        "test_pii_gate.PiiGateTests.test_missing_scrubber_stops_processing",
        "test_pii_gate.scrub_text",
        lambda text, scrubber: text,
    )
    run_case(
        "test_fetch_addresses.FetchAddressTests.test_one_nonpublic_answer_rejects_the_entire_set",
        "rasid_ai.fetch_addresses.public_address",
        ip_address,
    )
    run_case(
        "test_response_contract.ResponseContractTests.test_missing_fields_and_nonfinal_agents_are_rejected",
        "rasid_ai.response_contract.ResponseContract.validate",
        lambda self, payload, **kwargs: payload,
    )
    print("All three offline failure-detection checks passed.")


if __name__ == "__main__":
    main()
