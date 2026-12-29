"""DE-T-032: calibration framework and genuine-pair evaluation tests.

All labeled pairs here are synthetic *framework fixtures* used to verify
recall arithmetic, version checks, and fail-closed behavior. They are NOT
authorized genuine labeled pairs and are never used for final calibration or
production threshold acceptance.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from duplicates import (  # noqa: E402
    CalibrationError,
    evaluate_labeled_pairs,
    require_approved_calibration,
)
from duplicates.calibration import (  # noqa: E402
    CALIBRATION_FRAMEWORK_VERSION,
    check_calibration_compatibility,
    validate_calibration,
)
from duplicates.engine import (  # noqa: E402
    ENGINE_VERSION,
    TEMPORARY_NEAR_DUPLICATE_THRESHOLD,
)
from duplicates.exact import NORMALIZATION_VERSION  # noqa: E402
from duplicates.ngram import NGRAM_ALGORITHM_VERSION  # noqa: E402


def calibration_doc(**overrides):
    doc = {
        "calibrationVersion": CALIBRATION_FRAMEWORK_VERSION,
        "sampleId": "framework-fixture-only",
        "sampleVersion": "v0",
        "sourceProvenance": "synthetic framework unit test; not a genuine sample",
        "sampleAuthorized": True,
        "normalizationVersion": NORMALIZATION_VERSION,
        "ngramAlgorithmVersion": NGRAM_ALGORITHM_VERSION,
        "engineVersion": ENGINE_VERSION,
        "threshold": TEMPORARY_NEAR_DUPLICATE_THRESHOLD,
        "thresholdStatus": "temporary",
        "approved": False,
    }
    doc.update(overrides)
    return doc


def framework_pairs():
    return [
        {"pairId": f"dup-{i}", "label": "duplicate", "textA": "hello world", "textB": "Hello, WORLD!"}
        for i in range(9)
    ] + [
        {"pairId": "boundary-1", "label": "duplicate", "textA": "hello world", "textB": "hello worlds"},
        {"pairId": "neg-1", "label": "non_duplicate", "textA": "hello world", "textB": "unrelated topic"},
    ]


class CalibrationMetadataTests(unittest.TestCase):
    def test_valid_metadata_and_incompatible_versions(self):
        doc = validate_calibration(calibration_doc())
        self.assertEqual(check_calibration_compatibility(doc)["status"], "ok")
        for field, value in (
            ("calibrationVersion", "old-framework"),
            ("threshold", 1.5),
            ("approved", "yes"),
        ):
            with self.subTest(field=field):
                with self.assertRaises(CalibrationError):
                    validate_calibration(calibration_doc(**{field: value}))
        for field, value in (
            ("normalizationVersion", "old-normalize"),
            ("ngramAlgorithmVersion", "old-ngram"),
            ("engineVersion", "old-engine"),
        ):
            with self.subTest(field=field):
                with self.assertRaises(CalibrationError):
                    check_calibration_compatibility(calibration_doc(**{field: value}))

    def test_model_identity_change_invalidates_calibration(self):
        model = {"modelId": "example-model", "revision": "rev-1"}
        doc = calibration_doc(modelIdentity=model)
        check_calibration_compatibility(doc, model_identity=model)
        with self.assertRaises(CalibrationError):
            check_calibration_compatibility(
                doc, model_identity={"modelId": "example-model", "revision": "rev-2"}
            )


class EvaluationTests(unittest.TestCase):
    def test_recall_calculation_boundary_and_temporary_status(self):
        report = evaluate_labeled_pairs(framework_pairs(), calibration_doc())
        self.assertEqual(report["status"], "temporary_unapproved")
        self.assertEqual(report["pairCount"], 11)
        self.assertEqual(report["metrics"]["true_positive"], 10)
        self.assertEqual(report["metrics"]["false_negative"], 0)
        self.assertAlmostEqual(report["recall"], 1.0)
        self.assertEqual(report["boundaryCaseIds"], ["boundary-1"])
        self.assertEqual(report["thresholdStatus"], "temporary")
        self.assertEqual(report["approvalState"], "pending")
        with self.assertRaises(CalibrationError):
            require_approved_calibration(report)

    def test_final_acceptance_requires_recall_and_approval(self):
        final_doc = calibration_doc(thresholdStatus="final", approved=True)
        report = evaluate_labeled_pairs(framework_pairs(), final_doc)
        self.assertEqual(report["status"], "final_accepted")
        self.assertEqual(require_approved_calibration(report)["status"], "ok")

        missed = [
            {"pairId": "dup-1", "label": "duplicate", "textA": "hello world", "textB": "Hello, WORLD!"},
            {"pairId": "dup-2", "label": "duplicate", "textA": "alpha", "textB": "omega"},
        ]
        low_recall = evaluate_labeled_pairs(missed, final_doc)
        self.assertAlmostEqual(low_recall["recall"], 0.5)
        self.assertEqual(low_recall["status"], "temporary_unapproved")
        with self.assertRaises(CalibrationError):
            require_approved_calibration(low_recall)

    def test_missing_calibration_and_unauthorized_sample_fail_closed(self):
        with self.assertRaises(CalibrationError):
            require_approved_calibration(None)
        with self.assertRaises(CalibrationError):
            evaluate_labeled_pairs(
                framework_pairs(), calibration_doc(sampleAuthorized=False)
            )

    def test_invalid_and_insufficient_pairs_fail_closed(self):
        for pairs in (
            [],
            [{"pairId": "x", "label": "unknown", "textA": "a", "textB": "b"}],
            [
                {"pairId": "same", "label": "duplicate", "textA": "a", "textB": "a"},
                {"pairId": "same", "label": "duplicate", "textA": "a", "textB": "a"},
            ],
            [{"pairId": "n1", "label": "non_duplicate", "textA": "a", "textB": "b"}],
            [{"pairId": "v1", "label": "duplicate", "textA": "a", "textB": "b", "vectorA": [1.0]}],
        ):
            with self.subTest(pairs=pairs):
                with self.assertRaises(CalibrationError):
                    evaluate_labeled_pairs(pairs, calibration_doc())


if __name__ == "__main__":
    unittest.main()
