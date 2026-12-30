"""DE-T-031: local manifest build, immutable copy, and restore-parity tests."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipelines.manifest_toolkit import (  # noqa: E402
    ManifestToolkitError,
    build_manifest,
    copy_version,
    write_manifest,
)
from pipelines.manifests import (  # noqa: E402
    ManifestVerificationError,
    verify_manifest_data,
    verify_restore,
)

EVIDENCE = {
    "source": "source-registry:v1",
    "schema": "record-schema:v1",
    "processing": "scrub:v1",
    "config": "config/embeddings.json",
}
LEAKAGE = "c" * 64


class ManifestToolkitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.source = self.base / "data"
        self.source.mkdir()
        (self.source / "part-000.bin").write_bytes(b"alpha")
        (self.source / "part-001.bin").write_bytes(b"beta")

    def test_build_and_write_manifest(self):
        doc = build_manifest(
            purpose="kb",
            dataset_version="v1",
            evidence=EVIDENCE,
            data_root=self.source,
            leakage_report_digest=LEAKAGE,
        )
        self.assertEqual(len(doc["files"]), 2)
        path = self.base / "manifest.json"
        evidence = write_manifest(doc, path)
        self.assertEqual(evidence["action"], "write-manifest")
        self.assertEqual(evidence["versions"], ["kb:v1"])
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), doc)

    def test_invalid_arguments_and_existing_target_rejected(self):
        with self.assertRaises(ManifestToolkitError) as caught:
            build_manifest(
                purpose="kb",
                dataset_version="bad version",
                evidence=EVIDENCE,
                data_root=self.source,
                leakage_report_digest=LEAKAGE,
            )
        self.assertEqual(caught.exception.reason, "MANIFEST_VERSION_INVALID")
        with self.assertRaises(ManifestToolkitError):
            build_manifest(
                purpose="kb",
                dataset_version="v1",
                evidence={"source": "x"},
                data_root=self.source,
                leakage_report_digest=LEAKAGE,
            )
        with self.assertRaises(ManifestVerificationError):
            build_manifest(
                purpose="kb",
                dataset_version="v1",
                evidence=EVIDENCE,
                data_root=self.source,
                leakage_report_digest="short",
            )
        doc = build_manifest(
            purpose="kb",
            dataset_version="v1",
            evidence=EVIDENCE,
            data_root=self.source,
            leakage_report_digest=LEAKAGE,
        )
        path = self.base / "manifest.json"
        write_manifest(doc, path)
        with self.assertRaises(ManifestToolkitError) as caught:
            write_manifest(doc, path)
        self.assertEqual(caught.exception.reason, "MANIFEST_TARGET_EXISTS")

    def test_write_rejects_version_overwrite_against_known_manifest(self):
        doc = build_manifest(
            purpose="kb",
            dataset_version="v1",
            evidence=EVIDENCE,
            data_root=self.source,
            leakage_report_digest=LEAKAGE,
        )
        known = self.base / "known.json"
        write_manifest(doc, known)
        changed = dict(doc, leakageReportDigest="d" * 64)
        with self.assertRaises(ManifestVerificationError) as caught:
            write_manifest(changed, self.base / "new.json", known_manifest_paths=[known])
        self.assertEqual(caught.exception.reason, "VERSION_OVERWRITE")

    def test_copy_version_detects_modification_and_refuses_overwrite(self):
        doc = build_manifest(
            purpose="kb",
            dataset_version="v1",
            evidence=EVIDENCE,
            data_root=self.source,
            leakage_report_digest=LEAKAGE,
        )
        manifest = self.base / "manifest.json"
        write_manifest(doc, manifest)
        target = self.base / "copy"
        evidence = copy_version(
            manifest_path=manifest,
            source_root=self.source,
            target_root=target,
        )
        self.assertEqual(evidence["action"], "copy-version")
        self.assertEqual(evidence["fileCount"], 2)
        self.assertFalse(evidence["productionBackupAccepted"])

        with self.assertRaises(ManifestToolkitError) as caught:
            copy_version(
                manifest_path=manifest,
                source_root=self.source,
                target_root=target,
            )
        self.assertEqual(caught.exception.reason, "TARGET_NOT_EMPTY")

        (target / "part-000.bin").write_bytes(b"tampered")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_restore(manifest, target)
        self.assertEqual(caught.exception.reason, "RESTORE_HASH_MISMATCH")

    def test_file_replacement_detected_by_data_and_restore_verification(self):
        (self.source / "part-000.bin").write_bytes(b"alpha-replaced")
        doc = build_manifest(
            purpose="kb",
            dataset_version="v1",
            evidence=EVIDENCE,
            data_root=self.source,
            leakage_report_digest=LEAKAGE,
        )
        manifest = self.base / "manifest.json"
        write_manifest(doc, manifest)
        self.assertEqual(
            doc["files"]["part-000.bin"],
            hashlib.sha256(b"alpha-replaced").hexdigest(),
        )
        (self.source / "part-000.bin").write_bytes(b"alpha")
        with self.assertRaises(ManifestVerificationError) as caught:
            verify_manifest_data(manifest, self.source, content_overlap_verified=True)
        self.assertEqual(caught.exception.reason, "DATA_HASH_MISMATCH")


if __name__ == "__main__":
    unittest.main()
