"""DE-T-032 F-02: trusted approval digest binding tests.

Pinned digests in these tests represent an external owner-approved reference;
they are NOT an approval mechanism or production pinning location.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from duplicates.approval import (  # noqa: E402
    ApprovalBindingError,
    canonical_report_digest,
    verify_approval_binding,
)
from duplicates.calibration import (  # noqa: E402
    CALIBRATION_FRAMEWORK_VERSION,
    CalibrationError,
    require_approved_calibration,
)
from duplicates.cosine import COSINE_ALGORITHM_VERSION  # noqa: E402
from duplicates.engine import ENGINE_VERSION  # noqa: E402
from duplicates.exact import NORMALIZATION_VERSION  # noqa: E402
from duplicates.ngram import NGRAM_ALGORITHM_VERSION  # noqa: E402


def approved_report():
    return {
        "action": "calibration-report",
        "status": "final_accepted",
        "calibrationVersion": CALIBRATION_FRAMEWORK_VERSION,
        "sampleId": "framework-fixture-only",
        "sampleVersion": "v0",
        "normalizationVersion": NORMALIZATION_VERSION,
        "ngramAlgorithmVersion": NGRAM_ALGORITHM_VERSION,
        "engineVersion": ENGINE_VERSION,
        "cosineAlgorithmVersion": COSINE_ALGORITHM_VERSION,
        "thresholdStatus": "final",
        "approvalState": "approved",
        "recall": 1.0,
        "modelIdentity": None,
    }


class ApprovalBindingTests(unittest.TestCase):
    def test_canonical_digest_is_deterministic_and_format_independent(self):
        report = approved_report()
        first = canonical_report_digest(report)
        self.assertEqual(first, canonical_report_digest(json.loads(json.dumps(report))))
        reformatted = json.loads(json.dumps(report, sort_keys=True, indent=2))
        self.assertEqual(first, canonical_report_digest(reformatted))

    def test_missing_invalid_and_mismatched_expected_digest_rejected(self):
        expected = canonical_report_digest(approved_report())
        for bad in (None, "", "short", "A" * 64, "g" * 64):
            with self.subTest(expected=bad):
                with self.assertRaises(ApprovalBindingError) as caught:
                    verify_approval_binding(approved_report(), bad)
                self.assertIn(
                    str(caught.exception),
                    {
                        "CALIBRATION_APPROVAL_DIGEST_MISSING",
                        "CALIBRATION_APPROVAL_DIGEST_INVALID",
                    },
                )
        tampered = dict(approved_report(), recall=0.95)
        with self.assertRaises(ApprovalBindingError) as caught:
            verify_approval_binding(tampered, expected)
        self.assertEqual(str(caught.exception), "CALIBRATION_APPROVAL_DIGEST_MISMATCH")

    def test_approval_binding_runs_before_self_declared_status(self):
        report = approved_report()
        expected = canonical_report_digest(report)
        self.assertEqual(
            require_approved_calibration(report, approved_report_digest=expected)["status"],
            "ok",
        )
        tampered = dict(report, recall_note="x")
        with self.assertRaises(CalibrationError) as caught:
            require_approved_calibration(tampered, approved_report_digest=expected)
        self.assertEqual(str(caught.exception), "CALIBRATION_APPROVAL_DIGEST_MISMATCH")

    def test_f01_stale_report_rejected_even_with_matching_digest(self):
        stale = dict(approved_report(), calibrationVersion="de-calibration-v0")
        stale_digest = canonical_report_digest(stale)
        with self.assertRaises(CalibrationError) as caught:
            require_approved_calibration(stale, approved_report_digest=stale_digest)
        self.assertEqual(str(caught.exception), "CALIBRATION_FRAMEWORK_VERSION_INCOMPATIBLE")


if __name__ == "__main__":
    unittest.main()
