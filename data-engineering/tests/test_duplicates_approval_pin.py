"""DE-T-032 Decision A: Git-tracked trusted calibration approval pin tests."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from duplicates.approval import (  # noqa: E402
    CANONICALIZATION_VERSION,
    DIGEST_ALGORITHM,
    ApprovalBindingError,
    canonical_report_digest,
    default_approval_pin_path,
    load_approval_pin,
    require_trusted_approval,
)
from duplicates.calibration import (  # noqa: E402
    CALIBRATION_FRAMEWORK_VERSION,
    CalibrationError,
    require_approved_calibration,
)
from duplicates.config import (  # noqa: E402
    authoritative_embedding_config,
    authoritative_model_identity,
    authoritative_vector_size,
)
from duplicates.cosine import COSINE_ALGORITHM_VERSION  # noqa: E402
from duplicates.engine import ENGINE_VERSION  # noqa: E402
from duplicates.exact import NORMALIZATION_VERSION  # noqa: E402
from duplicates.ngram import NGRAM_ALGORITHM_VERSION  # noqa: E402


def approved_report():
    cfg = authoritative_embedding_config()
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
        "modelIdentity": authoritative_model_identity(cfg),
        "expectedVectorDimension": authoritative_vector_size(cfg),
    }


def pin_doc(report, **overrides):
    cfg = authoritative_embedding_config()
    doc = {
        "contract": "de-calibration-approval-pin",
        "version": 1,
        "status": "APPROVED",
        "approvalState": "APPROVED",
        "canonicalization": CANONICALIZATION_VERSION,
        "digestAlgorithm": DIGEST_ALGORITHM,
        "expectedReportDigest": canonical_report_digest(report),
        "sampleId": "framework-fixture-only",
        "sampleVersion": "v0",
        "modelIdentity": authoritative_model_identity(cfg),
        "approvedBy": "owner-fixture",
        "approvalReference": "fixture-review",
        "notes": "isolated test fixture; not a production approval",
    }
    doc.update(overrides)
    return doc


class ApprovalPinTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.cfg = authoritative_embedding_config()
        self.model = authoritative_model_identity(self.cfg)
        self.dim = authoritative_vector_size(self.cfg)
        self.report = approved_report()

    def write_pin(self, doc, name="approved-calibration.json"):
        path = self.base / name
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def test_tracked_pin_path_and_pending_state(self):
        pin_path = default_approval_pin_path()
        self.assertEqual(
            pin_path,
            Path(__file__).resolve().parents[1]
            / "contracts"
            / "calibration"
            / "approved-calibration.json",
        )
        doc = json.loads(pin_path.read_text(encoding="utf-8"))
        self.assertEqual(doc["status"], "PENDING")
        self.assertEqual(doc["approvalState"], "UNAPPROVED")
        self.assertIsNone(doc["expectedReportDigest"])
        with self.assertRaises(ApprovalBindingError) as caught:
            load_approval_pin(pin_path)
        self.assertEqual(str(caught.exception), "APPROVAL_PIN_PENDING")

    def test_missing_malformed_and_pending_pin_fail_closed(self):
        report = self.report
        for label, content, reason in (
            ("missing", None, "APPROVAL_PIN_UNREADABLE"),
            ("bad_json", "{not json", "APPROVAL_PIN_INVALID_JSON"),
            ("shape", "{}", "APPROVAL_PIN_SHAPE_INVALID"),
            (
                "pending",
                json.dumps(pin_doc(report, status="PENDING", approvalState="UNAPPROVED")),
                "APPROVAL_PIN_PENDING",
            ),
            (
                "no_digest",
                json.dumps(pin_doc(report, expectedReportDigest=None)),
                "APPROVAL_PIN_DIGEST_MISSING",
            ),
            (
                "bad_digest",
                json.dumps(pin_doc(report, expectedReportDigest="A" * 64)),
                "APPROVAL_PIN_DIGEST_INVALID",
            ),
            (
                "bad_canonicalization",
                json.dumps(pin_doc(report, canonicalization="other:v1")),
                "APPROVAL_PIN_CANONICALIZATION_INVALID",
            ),
            (
                "bad_algorithm",
                json.dumps(pin_doc(report, digestAlgorithm="MD5")),
                "APPROVAL_PIN_DIGEST_ALGORITHM_INVALID",
            ),
            (
                "bad_metadata",
                json.dumps(pin_doc(report, approvedBy="")),
                "APPROVAL_PIN_METADATA_MISSING",
            ),
            (
                "bad_model_identity",
                json.dumps(pin_doc(report, modelIdentity={"modelId": "x"})),
                "APPROVAL_PIN_MODEL_IDENTITY_INVALID",
            ),
        ):
            with self.subTest(case=label):
                path = self.base / f"{label}.json"
                if content is not None:
                    path.write_text(content, encoding="utf-8")
                with self.assertRaises(ApprovalBindingError) as caught:
                    require_trusted_approval(report, pin_path=path)
                self.assertEqual(str(caught.exception), reason)

    def test_valid_pin_passes_and_modified_report_fails(self):
        pin = self.write_pin(pin_doc(self.report))
        evidence = require_trusted_approval(
            self.report, pin_path=pin, model_identity=self.model
        )
        self.assertEqual(evidence["status"], "ok")
        self.assertEqual(evidence["sampleId"], "framework-fixture-only")

        modified = dict(self.report, recall=0.96)
        with self.assertRaises(ApprovalBindingError) as caught:
            require_trusted_approval(modified, pin_path=pin, model_identity=self.model)
        self.assertEqual(str(caught.exception), "CALIBRATION_APPROVAL_DIGEST_MISMATCH")

        with self.assertRaises(ApprovalBindingError) as caught:
            require_trusted_approval(
                self.report,
                pin_path=pin,
                model_identity={"modelId": "other", "revision": "rev"},
            )
        self.assertEqual(str(caught.exception), "APPROVAL_PIN_MODEL_IDENTITY_MISMATCH")

    def test_f01_f03_f04_still_enforced_with_trusted_pin(self):
        pin = self.write_pin(pin_doc(self.report))
        stale = dict(
            self.report,
            calibrationVersion="de-calibration-v0",
            normalizationVersion="old-normalize-v0",
            engineVersion="old-engine-v0",
        )
        stale_pin = self.write_pin(pin_doc(stale), "stale-pin.json")
        with self.assertRaises(CalibrationError) as caught:
            require_approved_calibration(
                stale,
                model_identity=self.model,
                expected_dimension=self.dim,
                approved_report_digest=canonical_report_digest(stale),
            )
        self.assertEqual(str(caught.exception), "CALIBRATION_FRAMEWORK_VERSION_INCOMPATIBLE")
        with self.assertRaises(CalibrationError):
            require_approved_calibration(
                self.report,
                model_identity={"modelId": "other", "revision": "rev"},
                expected_dimension=self.dim,
            )
        with self.assertRaises(CalibrationError):
            require_approved_calibration(
                self.report, model_identity=self.model, expected_dimension=self.dim - 1
            )
        # Sanity: valid report/binding combination still passes.
        self.assertEqual(
            require_trusted_approval(self.report, pin_path=pin, model_identity=self.model)[
                "status"
            ],
            "ok",
        )


if __name__ == "__main__":
    unittest.main()
