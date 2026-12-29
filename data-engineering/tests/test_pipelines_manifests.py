"""DE-T-070: local manifest verification and evidence tests."""

from __future__ import annotations

import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from duplicates.approval import (  # noqa: E402
    CANONICALIZATION_VERSION,
    DIGEST_ALGORITHM,
    canonical_report_digest,
)
from pipelines.manifests import (  # noqa: E402
    ManifestError,
    ManifestVerificationError,
    hash_directory,
    load_manifest,
    verify_hash_parity,
    verify_manifest_data,
    verify_manifests,
    verify_restore,
    verify_version_append,
)

HASH_A = "a" * 64
HASH_B = "b" * 64
HASH_C = "c" * 64


def manifest_doc(**overrides):
    doc = {
        "purpose": "kb",
        "datasetVersion": "v1",
        "evidence": {
            "source": "source-registry:v1",
            "schema": "record-schema:v1",
            "processing": "scrub:v1",
            "config": "config/embeddings.json",
        },
        "files": {"part-000.parquet": HASH_A},
        "leakageReportDigest": HASH_C,
    }
    doc.update(overrides)
    return doc


class TempManifestMixin:
    def write_json(self, doc, name="manifest.json"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / name
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def _root_with_file(self, content=b"hello"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "part-000.parquet").write_bytes(content)
        digest = hashlib.sha256(content).hexdigest()
        return root, digest


class ManifestStructureTests(TempManifestMixin, unittest.TestCase):
    def test_valid_manifest_accepted(self):
        path = self.write_json(manifest_doc())
        evidence = verify_manifests([path], manifests_only=True)
        self.assertEqual(evidence["status"], "ok")
        self.assertEqual(evidence["mode"], "manifests-only")
        self.assertEqual(evidence["manifestCount"], 1)
        self.assertEqual(evidence["fileCount"], 1)
        self.assertEqual(evidence["versions"], ["kb:v1"])

    def test_unknown_keys_rejected(self):
        path = self.write_json(manifest_doc(extra="x"))
        with self.assertRaises(ManifestError) as caught:
            verify_manifests([path])
        self.assertEqual(caught.exception.reason, "MANIFEST_SHAPE_INVALID")

    def test_invalid_purpose_and_version_rejected(self):
        for key, value in (("purpose", "other"), ("datasetVersion", "bad version")):
            with self.subTest(key=key):
                path = self.write_json(manifest_doc(**{key: value}))
                with self.assertRaises(ManifestError):
                    verify_manifests([path])

    def test_path_traversal_and_bad_hash_rejected(self):
        for bad_files in (
            {"../escape": HASH_A},
            {"/abs": HASH_A},
            {"ok": "not-a-hash"},
            {},
            {"one": HASH_A, "two": HASH_A},
        ):
            with self.subTest(files=bad_files):
                path = self.write_json(manifest_doc(files=bad_files))
                with self.assertRaises((ManifestError, ManifestVerificationError)):
                    verify_manifests([path])

    def test_invalid_evidence_rejected(self):
        for evidence in (
            None,
            {"source": "s"},
            {"source": "s", "schema": "x", "processing": "p", "config": " "},
        ):
            with self.subTest(evidence=evidence):
                path = self.write_json(manifest_doc(evidence=evidence))
                with self.assertRaises(ManifestError) as caught:
                    verify_manifests([path])
                self.assertEqual(caught.exception.reason, "MANIFEST_EVIDENCE_INVALID")

    def test_missing_leakage_digest_rejected(self):
        path = self.write_json(manifest_doc(leakageReportDigest=None))
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifests([path])
        self.assertEqual(caught.exception.reason, "LEAKAGE_DIGEST_MISSING")

    def test_missing_file_and_invalid_json_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ManifestError):
                verify_manifests([Path(directory) / "missing.json"])
            bad = Path(directory) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            with self.assertRaises(ManifestError):
                verify_manifests([bad])

    def test_no_paths_fails(self):
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifests([])
        self.assertEqual(caught.exception.reason, "NO_MANIFESTS_PROVIDED")


class ManifestCrossChecksTests(TempManifestMixin, unittest.TestCase):
    def test_duplicate_version_identity_rejected(self):
        first = self.write_json(manifest_doc(files={"a": HASH_A}), "one.json")
        second = self.write_json(manifest_doc(files={"b": HASH_B}), "two.json")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifests([first, second])
        self.assertEqual(caught.exception.reason, "VERSION_DUPLICATE")

    def test_hash_duplicate_across_manifests_rejected(self):
        first = self.write_json(
            manifest_doc(purpose="kb", datasetVersion="v1", files={"a": HASH_A}),
            "one.json",
        )
        second = self.write_json(
            manifest_doc(purpose="test_open", datasetVersion="v1", files={"b": HASH_A}),
            "two.json",
        )
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifests([first, second])
        self.assertEqual(caught.exception.reason, "DUPLICATE_FILE_HASH")

    def test_distinct_manifests_pass(self):
        first = self.write_json(
            manifest_doc(purpose="kb", datasetVersion="v1", files={"a": HASH_A}),
            "one.json",
        )
        second = self.write_json(
            manifest_doc(purpose="test_open", datasetVersion="v1", files={"b": HASH_B}),
            "two.json",
        )
        evidence = verify_manifests([first, second])
        self.assertEqual(evidence["manifestCount"], 2)
        self.assertEqual(evidence["fileCount"], 2)


class ManifestDataVerificationTests(TempManifestMixin, unittest.TestCase):
    def _approved_report(self):
        # Framework fixture only: NOT genuine labeled calibration evidence.
        from duplicates.calibration import (
            CALIBRATION_FRAMEWORK_VERSION,
            evaluate_labeled_pairs,
        )
        from duplicates.engine import ENGINE_VERSION, TEMPORARY_NEAR_DUPLICATE_THRESHOLD
        from duplicates.exact import NORMALIZATION_VERSION
        from duplicates.ngram import NGRAM_ALGORITHM_VERSION

        calibration = {
            "calibrationVersion": CALIBRATION_FRAMEWORK_VERSION,
            "sampleId": "framework-fixture-only",
            "sampleVersion": "v0",
            "sourceProvenance": "synthetic framework integration test; not genuine",
            "sampleAuthorized": True,
            "normalizationVersion": NORMALIZATION_VERSION,
            "ngramAlgorithmVersion": NGRAM_ALGORITHM_VERSION,
            "engineVersion": ENGINE_VERSION,
            "threshold": TEMPORARY_NEAR_DUPLICATE_THRESHOLD,
            "thresholdStatus": "final",
            "approved": True,
        }
        pairs = [
            {"pairId": "p1", "label": "duplicate", "textA": "hello", "textB": "HELLO"},
            {"pairId": "p2", "label": "non_duplicate", "textA": "hello", "textB": "unrelated"},
        ]
        return evaluate_labeled_pairs(pairs, calibration)

    def _pin_for(self, report, *, digest=None, name="pin.json"):
        doc = {
            "contract": "de-calibration-approval-pin",
            "version": 1,
            "status": "APPROVED",
            "approvalState": "APPROVED",
            "canonicalization": CANONICALIZATION_VERSION,
            "digestAlgorithm": DIGEST_ALGORITHM,
            "expectedReportDigest": digest or canonical_report_digest(report),
            "sampleId": "framework-fixture-only",
            "sampleVersion": "v0",
            "modelIdentity": None,
            "approvedBy": "fixture",
            "approvalReference": "fixture",
            "notes": "isolated test fixture",
        }
        return self.write_json(doc, name)

    def test_matching_data_hash_passes_with_approved_calibration_report(self):
        root, digest = self._root_with_file()
        path = self.write_json(manifest_doc(files={"part-000.parquet": digest}))
        report = self._approved_report()
        pin = self._pin_for(report)
        evidence = verify_manifest_data(
            path,
            root,
            overlap_report=report,
            approval_pin_path=pin,
        )
        self.assertEqual(evidence["mode"], "verify-data")
        self.assertEqual(evidence["fileCount"], 1)
        self.assertEqual(evidence["calibrationSampleId"], "framework-fixture-only")

    def test_missing_or_temporary_calibration_fails_closed(self):
        root, digest = self._root_with_file()
        path = self.write_json(manifest_doc(files={"part-000.parquet": digest}))
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifest_data(path, root)
        self.assertEqual(caught.exception.reason, "CONTENT_OVERLAP_UNVERIFIED")

        report = self._approved_report()
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifest_data(path, root, overlap_report=report)
        self.assertEqual(caught.exception.reason, "APPROVAL_PIN_PENDING")

        pin = self._pin_for(report)
        temporary = dict(report, status="temporary_unapproved")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifest_data(
                path,
                root,
                overlap_report=temporary,
                approval_pin_path=pin,
            )
        self.assertEqual(caught.exception.reason, "CALIBRATION_APPROVAL_DIGEST_MISMATCH")

        stale = dict(report, normalizationVersion="old-normalize-v0")
        stale_pin = self._pin_for(stale, name="stale-pin.json")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifest_data(
                path,
                root,
                overlap_report=stale,
                approval_pin_path=stale_pin,
            )
        self.assertEqual(caught.exception.reason, "CALIBRATION_NOT_APPROVED")

        bad_pin = self._pin_for(report, digest="z" * 64, name="bad-pin.json")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifest_data(
                path,
                root,
                overlap_report=report,
                approval_pin_path=bad_pin,
            )
        self.assertEqual(caught.exception.reason, "APPROVAL_PIN_DIGEST_INVALID")

    def test_hash_mismatch_missing_and_unexpected_files_fail(self):
        root, digest = self._root_with_file()
        bad_hash = "f" * 64
        report = self._approved_report()
        pin = self._pin_for(report)
        path = self.write_json(manifest_doc(files={"part-000.parquet": bad_hash}))
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifest_data(
                path, root, overlap_report=report, approval_pin_path=pin
            )
        self.assertEqual(caught.exception.reason, "DATA_HASH_MISMATCH")

        path = self.write_json(manifest_doc(files={"missing.parquet": digest}))
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifest_data(
                path, root, overlap_report=report, approval_pin_path=pin
            )
        self.assertEqual(caught.exception.reason, "DATA_FILE_MISSING")

        (root / "extra.txt").write_bytes(b"extra")
        path = self.write_json(manifest_doc(files={"part-000.parquet": digest}))
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifest_data(
                path, root, overlap_report=report, approval_pin_path=pin
            )
        self.assertEqual(caught.exception.reason, "DATA_FILE_UNEXPECTED")

    def test_invalid_data_root_fails(self):
        path = self.write_json(manifest_doc())
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ManifestVerificationError) as caught:
                verify_manifest_data(path, Path(directory) / "missing")
        self.assertEqual(caught.exception.reason, "DATA_ROOT_UNREADABLE")


class VersionImmutabilityAndRestoreTests(TempManifestMixin, unittest.TestCase):
    def test_identical_version_resubmission_is_idempotent(self):
        first = self.write_json(manifest_doc(), "one.json")
        second = self.write_json(manifest_doc(), "two.json")
        evidence = verify_version_append([first], second)
        self.assertEqual(evidence["action"], "verify-version-append")
        self.assertEqual(evidence["versions"], ["kb:v1"])

    def test_changed_manifest_for_same_version_is_overwrite(self):
        first = self.write_json(manifest_doc(), "one.json")
        second = self.write_json(manifest_doc(files={"other.bin": HASH_B}), "two.json")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_version_append([first], second)
        self.assertEqual(caught.exception.reason, "VERSION_OVERWRITE")

    def test_hash_directory_and_restore_parity(self):
        root, digest = self._root_with_file(b"restored")
        path = self.write_json(manifest_doc(files={"part-000.parquet": digest}))
        self.assertEqual(hash_directory(root), {"part-000.parquet": digest})
        self.assertEqual(verify_hash_parity(load_manifest(path), root), 1)
        evidence = verify_restore(path, root)
        self.assertEqual(evidence["action"], "verify-restore")
        self.assertEqual(evidence["mode"], "hash-parity-only")
        self.assertFalse(evidence["productionRestoreAccepted"])

    def test_restore_detects_modification_and_replacement(self):
        root, digest = self._root_with_file(b"original")
        path = self.write_json(manifest_doc(files={"part-000.parquet": digest}))
        (root / "part-000.parquet").write_bytes(b"modified")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_restore(path, root)
        self.assertEqual(caught.exception.reason, "RESTORE_HASH_MISMATCH")

        (root / "part-000.parquet").write_bytes(b"original")
        (root / "unexpected.parquet").write_bytes(b"original")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_restore(path, root)
        self.assertEqual(caught.exception.reason, "RESTORE_FILE_UNEXPECTED")

        (root / "part-000.parquet").rename(root / "renamed.parquet")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_restore(path, root)
        self.assertEqual(caught.exception.reason, "RESTORE_FILE_MISSING")

    def test_restore_missing_file_and_unreadable_root_fail(self):
        root, digest = self._root_with_file()
        path = self.write_json(manifest_doc(files={"absent.bin": digest}))
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_restore(path, root)
        self.assertEqual(caught.exception.reason, "RESTORE_FILE_MISSING")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_restore(path, Path(root) / "missing-root")
        self.assertEqual(caught.exception.reason, "DATA_ROOT_UNREADABLE")


if __name__ == "__main__":
    unittest.main()
