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
from duplicates.cosine import COSINE_ALGORITHM_VERSION  # noqa: E402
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


class ApprovedReportVersionCompatibilityTests(unittest.TestCase):
    def _approved_report(self):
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

    def test_valid_compatible_report_still_passes(self):
        evidence = require_approved_calibration(self._approved_report(), model_identity=None)
        self.assertEqual(evidence["status"], "ok")
        self.assertEqual(evidence["sampleId"], "framework-fixture-only")

    def test_f01_exact_stale_version_scenario_is_rejected(self):
        # Reproduces the exact audit F-01 probe that previously returned "ok".
        stale = {
            "action": "calibration-report",
            "status": "final_accepted",
            "calibrationVersion": "de-calibration-v0",
            "sampleId": "old",
            "sampleVersion": "v0",
            "normalizationVersion": "old-normalize-v0",
            "ngramAlgorithmVersion": "old-ngram-v0",
            "engineVersion": "old-engine-v0",
            "cosineAlgorithmVersion": COSINE_ALGORITHM_VERSION,
            "thresholdStatus": "final",
            "approvalState": "approved",
            "recall": 1.0,
            "modelIdentity": None,
        }
        with self.assertRaises(CalibrationError) as caught:
            require_approved_calibration(stale, model_identity=None)
        self.assertEqual(str(caught.exception), "CALIBRATION_FRAMEWORK_VERSION_INCOMPATIBLE")

    def test_each_stale_version_field_is_rejected_with_stable_reason(self):
        fields = {
            "calibrationVersion": "de-calibration-v0",
            "normalizationVersion": "old-normalize",
            "ngramAlgorithmVersion": "old-ngram",
            "engineVersion": "old-engine",
            "cosineAlgorithmVersion": "old-cosine",
        }
        for field, value in fields.items():
            with self.subTest(field=field):
                report = dict(self._approved_report(), **{field: value})
                with self.assertRaises(CalibrationError) as caught:
                    require_approved_calibration(report, model_identity=None)
                expected = (
                    "CALIBRATION_FRAMEWORK_VERSION_INCOMPATIBLE"
                    if field == "calibrationVersion"
                    else f"CALIBRATION_VERSION_INCOMPATIBLE:{field}"
                )
                self.assertEqual(str(caught.exception), expected)

    def test_missing_and_malformed_compatibility_fields_fail_closed(self):
        for field in (
            "calibrationVersion",
            "normalizationVersion",
            "ngramAlgorithmVersion",
            "engineVersion",
            "cosineAlgorithmVersion",
        ):
            with self.subTest(missing=field):
                report = self._approved_report()
                del report[field]
                with self.assertRaises(CalibrationError) as caught:
                    require_approved_calibration(report, model_identity=None)
                expected = (
                    "CALIBRATION_FRAMEWORK_VERSION_INCOMPATIBLE"
                    if field == "calibrationVersion"
                    else f"CALIBRATION_VERSION_FIELD_MISSING:{field}"
                )
                self.assertEqual(str(caught.exception), expected)

        for field in ("normalizationVersion", "cosineAlgorithmVersion"):
            with self.subTest(malformed=field):
                report = dict(self._approved_report(), **{field: "   "})
                with self.assertRaises(CalibrationError) as caught:
                    require_approved_calibration(report, model_identity=None)
                self.assertEqual(
                    str(caught.exception), f"CALIBRATION_VERSION_FIELD_INVALID:{field}"
                )

        for field, value in (
            ("action", "not-a-calibration-report"),
            ("recall", float("nan")),
            ("recall", 1.5),
            ("modelIdentity", "not-an-object"),
            ("modelIdentity", {"modelId": "m"}),
        ):
            with self.subTest(invalid=field):
                report = dict(self._approved_report(), **{field: value})
                with self.assertRaises(CalibrationError):
                    require_approved_calibration(report, model_identity=None)

    def test_incompatible_model_identity_and_unapproved_status_rejected(self):
        model = {"modelId": "example", "revision": "rev-1"}
        report = dict(self._approved_report(), modelIdentity=model)
        self.assertEqual(
            require_approved_calibration(report, model_identity=model)["status"], "ok"
        )
        with self.assertRaises(CalibrationError):
            require_approved_calibration(
                report, model_identity={"modelId": "example", "revision": "rev-2"}
            )
        with self.assertRaises(CalibrationError):
            require_approved_calibration(None)
        for overrides in (
            {"status": "temporary_unapproved"},
            {"approvalState": "pending"},
            {"thresholdStatus": "temporary"},
            {"recall": 0.90},
        ):
            with self.subTest(overrides=overrides):
                with self.assertRaises(CalibrationError):
                    require_approved_calibration(
                        dict(self._approved_report(), **overrides), model_identity=None
                    )


class AuthoritativeIdentityAndDimensionTests(unittest.TestCase):
    def setUp(self):
        from duplicates.config import (
            authoritative_embedding_config,
            authoritative_model_identity,
            authoritative_vector_size,
        )

        self.model = authoritative_model_identity(authoritative_embedding_config())
        self.dim = authoritative_vector_size(authoritative_embedding_config())
        self.report = {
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
            "modelIdentity": self.model,
            "expectedVectorDimension": self.dim,
        }

    def test_authoritative_model_identity_required_and_matched(self):
        self.assertEqual(
            require_approved_calibration(
                self.report, model_identity=self.model, expected_dimension=self.dim
            )["status"],
            "ok",
        )
        for overrides in (
            {"modelIdentity": None},
            {"modelIdentity": {"modelId": "other", "revision": "rev"}},
            {"modelIdentity": "bad"},
        ):
            with self.subTest(overrides=overrides):
                with self.assertRaises(CalibrationError):
                    require_approved_calibration(
                        dict(self.report, **overrides),
                        model_identity=self.model,
                        expected_dimension=self.dim,
                    )

    def test_authoritative_vector_dimension_required_and_matched(self):
        for overrides, expected_reason in (
            ({}, None),
            ({"expectedVectorDimension": None}, "CALIBRATION_VECTOR_DIMENSION_INCOMPATIBLE"),
            ({"expectedVectorDimension": self.dim + 1}, "CALIBRATION_VECTOR_DIMENSION_INCOMPATIBLE"),
            ({"expectedVectorDimension": "bad"}, "CALIBRATION_VECTOR_DIMENSION_INCOMPATIBLE"),
        ):
            report = dict(self.report)
            if expected_reason is None:
                del report["expectedVectorDimension"]
            else:
                report.update(overrides)
            with self.subTest(overrides=overrides):
                with self.assertRaises(CalibrationError) as caught:
                    require_approved_calibration(
                        report, model_identity=self.model, expected_dimension=self.dim
                    )
                if expected_reason:
                    self.assertEqual(str(caught.exception), expected_reason)

        with self.assertRaises(CalibrationError):
            require_approved_calibration(
                self.report,
                model_identity=self.model,
                expected_dimension=-1,
            )

    def test_evaluate_rejects_wrong_vector_dimension(self):
        calibration = calibration_doc(modelIdentity=self.model)
        valid = [0.0] * self.dim
        valid[0] = 1.0
        pairs = [
            {
                "pairId": "p1",
                "label": "duplicate",
                "textA": "hello",
                "textB": "hello",
                "vectorA": valid,
                "vectorB": valid,
            }
        ]
        report = evaluate_labeled_pairs(
            pairs,
            calibration,
            model_identity=self.model,
            expected_dimension=self.dim,
        )
        self.assertEqual(report["expectedVectorDimension"], self.dim)
        self.assertEqual(report["modelIdentity"], self.model)

        bad_pairs = [dict(pairs[0], vectorB=valid[:-1])]
        with self.assertRaises(CalibrationError):
            evaluate_labeled_pairs(
                bad_pairs,
                calibration,
                model_identity=self.model,
                expected_dimension=self.dim,
            )


class PairIntakeContractTests(unittest.TestCase):
    def test_contract_matches_actual_evaluator_shape(self):
        import json

        path = (
            Path(__file__).resolve().parents[1]
            / "contracts"
            / "calibration"
            / "pair-intake-contract.json"
        )
        doc = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(doc["status"], "PENDING_OWNER_DECISION")
        shape = doc["acceptedPairShape"]
        self.assertEqual(set(shape["required"]), {"pairId", "label", "textA", "textB"})
        self.assertEqual(shape["properties"]["label"]["enum"], ["duplicate", "non_duplicate"])
        self.assertEqual(
            set(shape["properties"]),
            {"pairId", "label", "textA", "textB", "vectorA", "vectorB"},
        )
        self.assertTrue(doc["openOwnerDecisions"])


if __name__ == "__main__":
    unittest.main()
