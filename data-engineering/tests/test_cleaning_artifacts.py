"""DE-T-030 (1C.2 Subtasks 5-7): trusted in-process build chain tests.

SYNTHETIC fixtures only. The synthetic source record, synthetic dataset
rows, and injected synthetic adapter prove CHAIN MECHANICS (pin
verification, ordering, cleaning enforcement, atomic publication,
manifest generation, determinism, fail-closed aborts). They are NOT
genuine-data acceptance: real AraFacts/AFND acceptance additionally
requires owner-approved bytes, verified column/mapping decisions, and
attribution evidence (see ADAPTER_MAPPING_APPROVAL_REQUIRED).
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import sources.adapters as ad  # noqa: E402
from cleaning.artifacts import (  # noqa: E402
    ARTIFACT_FILENAME,
    EVIDENCE_FILENAME,
    METADATA_FILENAME,
    ArtifactBuildError,
    build_cleaned_artifact,
    guard_manifest_data_root,
)
from cleaning.baseline import BASELINE_FIELDS  # noqa: E402
from cleaning.receipt import CLEANING_PIPELINE_VERSION  # noqa: E402
from sources.store import STORE_VERSION, SourceStoreError  # noqa: E402
from test_qdrant_payload import valid_payload  # noqa: E402
from test_source_gate import complete_record  # noqa: E402

from pii.loader import load_patterns  # noqa: E402

PATTERNS = load_patterns(Path(__file__).resolve().parents[1] / "contracts" / "pii" / "patterns.json")

SYN_ROW_CLEAN = {
    "sourceType": "FactCheck",
    "title": "Synthetic title",
    "url": "https://example.org/fact-check",
    "text": "Synthetic body fixture.",
    "category": "Scam",
    "sourceName": "Synthetic Source",
    "license": "Synthetic License Fixture",
    "datasetVersion": "synthetic-v1",
    "ingestedAt": "2026-12-26T00:00:00Z",
}


def synthetic_rows(n=3, *, bad_at=None):
    def adapter(dataset_path, stats=None, acquisition=None, dataset_version=None, metadata=None):
        for i in range(n):
            row = dict(SYN_ROW_CLEAN)
            if bad_at is not None and i == bad_at:
                row["category"] = "Unsure"  # contract-invalid: must abort
            yield row

    return adapter


class TrustedBuildTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        # dataset bytes + real pin
        self.dataset = self.base / "synthetic.parquet"
        self.dataset.write_bytes(b"synthetic dataset bytes for chain tests")
        self.pin = {
            "file": "data/synthetic.parquet",
            "sha256": hashlib.sha256(self.dataset.read_bytes()).hexdigest(),
            "byteLength": self.dataset.stat().st_size,
            "acquiredAt": "2026-12-30",
        }
        record = complete_record()
        record["sourceId"] = "synthetic-source"
        self.store_path = self.base / "store.json"
        self.store_path.write_text(
            json.dumps(
                {
                    "storeVersion": STORE_VERSION,
                    "note": "synthetic",
                    "sources": [
                        {
                            "sourceId": "synthetic-source",
                            "approvedPurposes": ["kb"],
                            "adapter": "synthetic-test",
                            "artifactMode": "qdrant-payload",
                            "pins": [self.pin],
                            "record": record,
                        }
                    ],
                },
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        ad.ADAPTERS["synthetic-test"] = synthetic_rows()
        self.addCleanup(ad.ADAPTERS.pop, "synthetic-test", None)
        self.out = self.base / "out"

    def build(self, **kwargs):
        kwargs.setdefault("batch_size", 2)
        return build_cleaned_artifact(
            "synthetic-source", self.dataset, self.out,
            store_path=self.store_path, **kwargs,
        )


class TrustedChainTests(TrustedBuildTestCase):
    def test_valid_build_produces_ordered_cleaned_artifact_and_evidence(self):
        summary = self.build()
        final = Path(summary["artifactDir"])
        lines = (final / ARTIFACT_FILENAME).read_bytes().splitlines(keepends=True)
        self.assertEqual(len(lines), 3)
        payloads = [json.loads(line) for line in lines]
        self.assertEqual([p["title"] for p in payloads], [SYN_ROW_CLEAN["title"]] * 3)
        for p in payloads:
            self.assertNotIn("purpose", p)
            self.assertEqual(set(p), set(SYN_ROW_CLEAN))
        evidence = json.loads((final / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
        self.assertEqual(evidence["purpose"], "kb")
        self.assertEqual(evidence["recordCount"], 3)
        self.assertEqual(evidence["batchCount"], 2)
        self.assertIs(evidence["trustAnchor"], False)
        artifact_bytes = (final / ARTIFACT_FILENAME).read_bytes()
        self.assertEqual(evidence["artifact"]["sha256"], hashlib.sha256(artifact_bytes).hexdigest())
        self.assertEqual(evidence["artifact"]["byteLength"], len(artifact_bytes))
        self.assertEqual(summary["artifactSha256"], hashlib.sha256(artifact_bytes).hexdigest())

    def test_deterministic_repeat_builds_identical_bytes(self):
        first = self.build()
        # rebuild into a second out root with the same inputs
        out2 = self.base / "out2"
        second = build_cleaned_artifact(
            "synthetic-source", self.dataset, out2, batch_size=2, store_path=self.store_path
        )
        self.assertEqual(first["artifactSha256"], second["artifactSha256"])
        b1 = (Path(first["artifactDir"]) / ARTIFACT_FILENAME).read_bytes()
        b2 = (Path(second["artifactDir"]) / ARTIFACT_FILENAME).read_bytes()
        self.assertEqual(b1, b2)
        # manifest over the artifact bytes is deterministic too
        from pipelines.manifest_toolkit import build_manifest

        evidence = {"source": "s", "schema": "sc", "processing": "p", "config": "c"}
        m1 = build_manifest(
            purpose="kb", dataset_version="v1", evidence=evidence,
            data_root=Path(first["artifactDir"]), leakage_report_digest="c" * 64,
        )
        m2 = build_manifest(
            purpose="kb", dataset_version="v1", evidence=evidence,
            data_root=Path(second["artifactDir"]), leakage_report_digest="c" * 64,
        )
        self.assertEqual(json.dumps(m1, sort_keys=True), json.dumps(m2, sort_keys=True))

    def test_dataset_bytes_and_store_untouched(self):
        before_bytes = self.dataset.read_bytes()
        before_store = self.store_path.read_text(encoding="utf-8")
        self.build()
        self.assertEqual(self.dataset.read_bytes(), before_bytes)
        self.assertEqual(self.store_path.read_text(encoding="utf-8"), before_store)

    def test_scrubbed_output_only_no_raw_pii_bytes(self):
        ad.ADAPTERS["synthetic-test"] = synthetic_rows(1)
        rows = [dict(SYN_ROW_CLEAN, text="اتصل على test@example.com")]

        def pii_adapter(_path, stats=None, acquisition=None, dataset_version=None, metadata=None):
            for row in rows:
                yield row

        ad.ADAPTERS["synthetic-test"] = pii_adapter
        summary = self.build(batch_size=1)
        artifact = (Path(summary["artifactDir"]) / ARTIFACT_FILENAME).read_bytes().decode("utf-8")
        self.assertIn("[EMAIL]", artifact)
        self.assertNotIn("test@example.com", artifact)
        self.assertNotIn("test@example.com", json.dumps(summary))


    def test_synth_adapter_metadata_published_deterministically_with_manifest(self):
        from cleaning.artifacts import METADATA_FILENAME
        from pipelines.manifest_toolkit import build_manifest

        def meta_adapter(path, stats=None, acquisition=None, dataset_version=None, metadata=None):
            for i in range(3):
                yield dict(SYN_ROW_CLEAN)
                metadata.append({"claimId": f"C{i}", "normalizedLabel": "False",
                                 "normalizedCategory": "Finance", "sourceLabel": None})

        ad.ADAPTERS["synthetic-test"] = meta_adapter
        summary = self.build()
        final = Path(summary["artifactDir"])
        meta_lines = (final / METADATA_FILENAME).read_bytes().splitlines()
        self.assertEqual(len(meta_lines), 3)
        self.assertEqual(json.loads(meta_lines[0])["claimId"], "C0")
        evidence = json.loads((final / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
        meta_bytes = (final / METADATA_FILENAME).read_bytes()
        self.assertEqual(
            evidence["metadata"],
            {
                "file": METADATA_FILENAME,
                "sha256": hashlib.sha256(meta_bytes).hexdigest(),
                "byteLength": len(meta_bytes),
                "recordCount": 3,
            },
        )
        doc = build_manifest(
            purpose="kb", dataset_version="v1",
            evidence={"source": "s", "schema": "sc", "processing": "p", "config": "c"},
            data_root=final, leakage_report_digest="c" * 64,
        )
        self.assertEqual(
            sorted(doc),
            ["datasetVersion", "evidence", "files", "leakageReportDigest", "purpose"],
        )
        self.assertEqual(
            sorted(doc["files"]),
            sorted([ARTIFACT_FILENAME, EVIDENCE_FILENAME, METADATA_FILENAME]),
        )


class FailClosedTests(TrustedBuildTestCase):
    def test_one_invalid_record_aborts_and_leaves_no_output(self):
        ad.ADAPTERS["synthetic-test"] = synthetic_rows(3, bad_at=1)
        with self.assertRaises(ArtifactBuildError) as caught:
            self.build()
        self.assertEqual(caught.exception.reason, "BUILD_RECORD_REJECTED")
        self.assertEqual(list(self.out.iterdir()), [])  # no partial artifact, no staging

    def test_tampered_dataset_bytes_rejected(self):
        same_length = b"X" * len(self.dataset.read_bytes())
        self.dataset.write_bytes(same_length)  # length matches, hash must not
        with self.assertRaises(ArtifactBuildError) as caught:
            self.build()
        self.assertEqual(caught.exception.reason, "BUILD_SOURCE_PIN_HASH_MISMATCH")
        self.assertFalse(self.out.exists() and any(self.out.iterdir()))

    def test_wrong_filename_rejected(self):
        moved = self.base / "other.parquet"
        self.dataset.rename(moved)
        with self.assertRaises(ArtifactBuildError) as caught:
            build_cleaned_artifact("synthetic-source", moved, self.out, store_path=self.store_path)
        self.assertEqual(caught.exception.reason, "BUILD_SOURCE_PIN_FILE_MISMATCH")

    def test_unknown_source_rejected(self):
        with self.assertRaises(SourceStoreError) as caught:
            build_cleaned_artifact("not-committed", self.dataset, self.out, store_path=self.store_path)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_APPROVED")

    def test_target_version_dir_is_immutable(self):
        self.build()
        with self.assertRaises(ArtifactBuildError) as caught:
            self.build()
        self.assertEqual(caught.exception.reason, "BUILD_TARGET_EXISTS")

    def test_ambiguous_purpose_store_rejected(self):
        doc = json.loads(self.store_path.read_text(encoding="utf-8"))
        doc["sources"][0]["approvedPurposes"] = ["kb", "baseline"]
        self.store_path.write_text(json.dumps(doc), encoding="utf-8")
        with self.assertRaises(ArtifactBuildError) as caught:
            self.build()
        self.assertEqual(caught.exception.reason, "SOURCE_PURPOSE_AMBIGUOUS")

    def test_adapter_error_propagates_reason(self):
        def boom(_path, stats=None, acquisition=None, dataset_version=None, metadata=None):
            raise ad.AdapterError("ADAPTER_MAPPING_APPROVAL_REQUIRED:x")
            yield  # generator

        ad.ADAPTERS["synthetic-test"] = boom
        with self.assertRaises(ad.AdapterError) as caught:
            self.build()
        self.assertEqual(
            caught.exception.reason, "ADAPTER_MAPPING_APPROVAL_REQUIRED:x"
        )
        self.assertEqual(list(self.out.iterdir()), [])


class NonTrustTests(TrustedBuildTestCase):
    """Origin is the executed chain; files are never origin proof."""

    def test_external_cleaning_result_is_not_a_build_input(self):
        import inspect

        from cleaning.pipeline import clean_records
        from test_source_gate import complete_record as cr

        receipt = clean_records(cr(), [dict(SYN_ROW_CLEAN, purpose="kb")], purpose="kb")
        params = inspect.signature(build_cleaned_artifact).parameters
        for forbidden in ("cleaning_result", "receipt", "result", "payloads"):
            self.assertNotIn(forbidden, params)
        # A forged artifact+evidence pair cannot make a directory a
        # trusted build: build writes only its own freshly derived dir.
        forged_dir = self.out / "synthetic-source-1.0.0"
        forged_dir.mkdir(parents=True)
        (forged_dir / ARTIFACT_FILENAME).write_bytes(b"forged\n")
        (forged_dir / EVIDENCE_FILENAME).write_text(
            json.dumps({"trustAnchor": True}), encoding="utf-8"
        )
        with self.assertRaises(ArtifactBuildError) as caught:
            self.build()
        self.assertEqual(caught.exception.reason, "BUILD_TARGET_EXISTS")
        # ...and the forged evidence never grants anything: the guard
        # only checks consistency, and a build ignores it entirely.

    def test_guard_detects_modified_artifact_bytes(self):
        summary = self.build()
        final = Path(summary["artifactDir"])
        (final / ARTIFACT_FILENAME).write_bytes(b"tampered after build\n")
        with self.assertRaises(ArtifactBuildError) as caught:
            guard_manifest_data_root(final)
        self.assertEqual(caught.exception.reason, "ARTIFACT_EVIDENCE_MISMATCH")

    def test_guard_accepts_intact_build_output(self):
        summary = self.build()
        guard_manifest_data_root(Path(summary["artifactDir"]))

    def test_guard_ignores_plain_directories(self):
        plain = self.base / "plain"
        plain.mkdir()
        (plain / "file.bin").write_bytes(b"generic")
        guard_manifest_data_root(plain)  # no-op for non-artifact roots

    def test_guard_rejects_unreadable_or_shaped_invalid_evidence(self):
        d = self.base / "weird"
        d.mkdir()
        (d / EVIDENCE_FILENAME).write_text("{bad", encoding="utf-8")
        with self.assertRaises(ArtifactBuildError) as caught:
            guard_manifest_data_root(d)
        self.assertEqual(caught.exception.reason, "ARTIFACT_EVIDENCE_UNREADABLE")
        (d / EVIDENCE_FILENAME).write_text(json.dumps({"artifact": {}}), encoding="utf-8")
        with self.assertRaises(ArtifactBuildError) as caught:
            guard_manifest_data_root(d)
        self.assertEqual(caught.exception.reason, "ARTIFACT_EVIDENCE_SHAPE_INVALID")


class RealSourceBlockTests(TrustedBuildTestCase):
    """AraFacts/AFND run the chain to their documented evidence limits."""

    def _store_for(self, source_id, adapter_name, pin):
        sources = {
            "arafacts": ("kb", "qdrant-payload"),
            "afnd": ("baseline", "baseline-record"),
        }
        purposes, mode = sources[source_id]
        pin = dict(pin)
        pin.setdefault("acquiredAt", None)
        record = complete_record()
        record["sourceId"] = source_id
        path = self.base / f"store-{source_id}.json"
        path.write_text(
            json.dumps(
                {
                    "storeVersion": STORE_VERSION,
                    "note": "synthetic pointer to real adapter for mechanics only",
                    "sources": [
                        {
                            "sourceId": source_id,
                            "approvedPurposes": [purposes],
                            "adapter": adapter_name,
                            "artifactMode": mode,
                            "pins": [pin],
                            "record": record,
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        return path

    def test_arafacts_never_completes_on_synthetic_stand_in_bytes(self):
        # The real pinned bytes are NOT local: any synthetic stand-in
        # must fail closed (missing dependency, schema, count, pin, or
        # acquisition), and no eligible artifact may be produced.
        dataset = self.base / "train-00000-of-00001-09119bcab074e0b9.parquet"
        dataset.write_bytes(b"fake pinned ara bytes")
        pin = {
            "file": "data/train-00000-of-00001-09119bcab074e0b9.parquet",
            "sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
            "byteLength": None,
        }
        store = self._store_for("arafacts", "arafacts", pin)
        with self.assertRaises((ad.AdapterError, ArtifactBuildError)) as caught:
            build_cleaned_artifact("arafacts", dataset, self.base / "ar", store_path=store)
        reason = getattr(caught.exception, "reason", "")
        self.assertIn(
            reason,
            {
                "PARQUET_DEPENDENCY_UNAVAILABLE",
                "SOURCE_SCHEMA_MISMATCH",
                "SOURCE_ROW_COUNT_MISMATCH",
                "SOURCE_ACQUISITION_METADATA_MISSING",
            },
        )
        self.assertFalse(
            (self.base / "ar").exists() and any((self.base / "ar").iterdir())
        )

    def test_afnd_baseline_build_succeeds_with_synthetic_bytes(self):
        # SYNTHETIC mechanics proof only (patched counts, synthetic zip):
        # the AFND baseline mode runs the trusted chain end to end.
        inner = self.base / "inner.zip"
        with zipfile.ZipFile(inner, "w") as z:
            z.writestr("AFND/sources.json", json.dumps({"source_1": "undecided"}))
            z.writestr(
                "AFND/Dataset/source_1/scraped_articles.json",
                json.dumps({"articles": [
                    {"title": "Synthetic title", "text": "اتصل على test@example.com", "published date": "2021-03-01"},
                ]}),
            )
        dataset = self.base / "AFND.zip"
        with zipfile.ZipFile(dataset, "w") as z:
            z.write(inner, "67mhx6hhzd-1/AFND.zip")
        original_sources, original_total = ad.AFND_EXPECTED_SOURCES, ad.AFND_EXPECTED_TOTAL
        ad.AFND_EXPECTED_SOURCES = 1
        ad.AFND_EXPECTED_TOTAL = 1
        self.addCleanup(setattr, ad, "AFND_EXPECTED_SOURCES", original_sources)
        self.addCleanup(setattr, ad, "AFND_EXPECTED_TOTAL", original_total)
        pin = {
            "file": "AFND.zip",
            "sha256": hashlib.sha256(dataset.read_bytes()).hexdigest(),
            "byteLength": dataset.stat().st_size,
        }
        store = self._store_for("afnd", "afnd", pin)
        summary = build_cleaned_artifact("afnd", dataset, self.base / "af", store_path=store, batch_size=1)
        self.assertEqual(summary["purpose"], "baseline")
        self.assertEqual(summary["artifactMode"], "baseline-record")
        lines = (Path(summary["artifactDir"]) / ARTIFACT_FILENAME).read_bytes().decode("utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        record = json.loads(lines[0])
        self.assertEqual(set(record), set(BASELINE_FIELDS))
        self.assertEqual(record["label"], "undecided")  # never dropped/mapped
        self.assertEqual(record["labelScope"], "source")
        self.assertEqual(record["sourceId"], "source_1")  # anonymized id preserved
        self.assertNotIn("url", record)
        self.assertNotIn("ingestedAt", record)
        self.assertIn("[EMAIL]", record["text"])  # PII scrubbed by the shared engine
        self.assertNotIn("test@example.com", record["text"])
        evidence = json.loads((Path(summary["artifactDir"]) / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
        self.assertEqual(evidence["adapterStats"]["afnd_label_undecided"], 1)
        # Deterministic: a second run into a fresh root yields identical bytes.
        summary2 = build_cleaned_artifact("afnd", dataset, self.base / "af2", store_path=store, batch_size=1)
        self.assertEqual(summary["artifactSha256"], summary2["artifactSha256"])

    def test_afnd_bad_archive_structural_fail_closed(self):
        dataset = self.base / "AFND.zip"
        dataset.write_bytes(b"fake")
        pin = {"file": "AFND.zip", "sha256": hashlib.sha256(b"fake").hexdigest(), "byteLength": 4}
        store = self._store_for("afnd", "afnd", pin)
        with self.assertRaises(ad.AdapterError) as caught:
            build_cleaned_artifact("afnd", dataset, self.base / "af2", store_path=store)
        self.assertEqual(caught.exception.reason, "SOURCE_ARCHIVE_INVALID")


class ManifestGuardHardeningTests(unittest.TestCase):
    """guard_manifest_data_root: legacy pass, recognized outputs fail closed."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def _entry(self, filename, data):
        return {
            "file": filename,
            "sha256": hashlib.sha256(data).hexdigest(),
            "byteLength": len(data),
        }

    def _valid_dir(self, name="case", *, with_metadata=True):
        root = self.base / name
        root.mkdir(parents=True)
        artifact_data = b'{"synthetic": 1}\n'
        (root / ARTIFACT_FILENAME).write_bytes(artifact_data)
        evidence = {
            "recordCount": 1,
            "artifact": self._entry(ARTIFACT_FILENAME, artifact_data),
        }
        if with_metadata:
            metadata_data = b'{"synthetic": 2}\n'
            (root / METADATA_FILENAME).write_bytes(metadata_data)
            entry = self._entry(METADATA_FILENAME, metadata_data)
            entry["recordCount"] = 1
            evidence["metadata"] = entry
        (root / EVIDENCE_FILENAME).write_text(
            json.dumps(evidence), encoding="utf-8"
        )
        return root

    def _assert_guard_fails(self, root, reason):
        with self.assertRaises(ArtifactBuildError) as caught:
            guard_manifest_data_root(root)
        self.assertEqual(caught.exception.reason, reason)

    def test_plain_legacy_directory_passes(self):
        root = self.base / "plain"
        root.mkdir()
        (root / "generic.bin").write_bytes(b"generic")
        guard_manifest_data_root(root)

    def test_artifact_without_evidence_fails(self):
        root = self.base / "noevidence"
        root.mkdir()
        (root / ARTIFACT_FILENAME).write_bytes(b"{}\n")
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_FILE_MISSING")

    def test_evidence_symlink_fails(self):
        root = self._valid_dir("evsym")
        target = self.base / "evidence-copy.json"
        target.write_bytes((root / EVIDENCE_FILENAME).read_bytes())
        (root / EVIDENCE_FILENAME).unlink()
        (root / EVIDENCE_FILENAME).symlink_to(target)
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_FILE_MISSING")

    def test_broken_evidence_symlink_fails(self):
        root = self.base / "brokenev"
        root.mkdir()
        (root / ARTIFACT_FILENAME).write_bytes(b"{}\n")
        (root / EVIDENCE_FILENAME).symlink_to(self.base / "missing-target.json")
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_FILE_MISSING")

    def test_artifact_symlink_fails(self):
        root = self._valid_dir("artsym")
        data = (root / ARTIFACT_FILENAME).read_bytes()
        outside = self.base / "outside.jsonl"
        outside.write_bytes(data)
        (root / ARTIFACT_FILENAME).unlink()
        (root / ARTIFACT_FILENAME).symlink_to(outside)
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_FILE_MISSING")

    def test_metadata_symlink_fails(self):
        root = self._valid_dir("metasym")
        data = (root / METADATA_FILENAME).read_bytes()
        outside = self.base / "outside-metadata.jsonl"
        outside.write_bytes(data)
        (root / METADATA_FILENAME).unlink()
        (root / METADATA_FILENAME).symlink_to(outside)
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_FILE_MISSING")

    def test_noncanonical_artifact_path_rejected(self):
        for bad_file in ("../escape.jsonl", "/tmp/escape.jsonl", "other.jsonl"):
            with self.subTest(file=bad_file):
                root = self._valid_dir("pathcase")
                evidence = json.loads((root / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
                evidence["artifact"]["file"] = bad_file
                (root / EVIDENCE_FILENAME).write_text(json.dumps(evidence), encoding="utf-8")
                self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_SHAPE_INVALID")
                shutil.rmtree(root)

    def test_invalid_sha256_rejected(self):
        for bad_sha in ("A" * 64, "a" * 63, "g" * 64, 123):
            with self.subTest(sha256=bad_sha):
                root = self._valid_dir("shacase")
                evidence = json.loads((root / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
                evidence["artifact"]["sha256"] = bad_sha
                (root / EVIDENCE_FILENAME).write_text(json.dumps(evidence), encoding="utf-8")
                self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_SHAPE_INVALID")
                shutil.rmtree(root)

    def test_invalid_byte_length_rejected(self):
        for bad_len in (True, -1, "12", 1.5):
            with self.subTest(byteLength=bad_len):
                root = self._valid_dir("lencase")
                evidence = json.loads((root / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
                evidence["artifact"]["byteLength"] = bad_len
                (root / EVIDENCE_FILENAME).write_text(json.dumps(evidence), encoding="utf-8")
                self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_SHAPE_INVALID")
                shutil.rmtree(root)

    def test_tampered_artifact_bytes_fail(self):
        root = self._valid_dir("tamperart")
        (root / ARTIFACT_FILENAME).write_bytes(b'{"synthetic": 9}\n')
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_MISMATCH")

    def test_tampered_metadata_bytes_fail(self):
        root = self._valid_dir("tampermeta")
        (root / METADATA_FILENAME).write_bytes(b'{"synthetic": 9}\n')
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_MISMATCH")

    def test_metadata_without_evidence_entry_fails(self):
        root = self._valid_dir("meta_noentry")
        evidence = json.loads((root / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
        del evidence["metadata"]
        (root / EVIDENCE_FILENAME).write_text(json.dumps(evidence), encoding="utf-8")
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_FILE_MISSING")

    def test_evidence_claims_missing_metadata_fails(self):
        root = self._valid_dir("meta_missing")
        (root / METADATA_FILENAME).unlink()
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_FILE_MISSING")

    def test_top_level_record_count_validated(self):
        for bad in (True, -1, "1", 1.5, None):
            with self.subTest(recordCount=bad):
                root = self._valid_dir("topcount")
                evidence = json.loads((root / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
                evidence["recordCount"] = bad
                (root / EVIDENCE_FILENAME).write_text(json.dumps(evidence), encoding="utf-8")
                self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_SHAPE_INVALID")
                shutil.rmtree(root)
        root = self._valid_dir("topcount_missing")
        evidence = json.loads((root / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
        del evidence["recordCount"]
        (root / EVIDENCE_FILENAME).write_text(json.dumps(evidence), encoding="utf-8")
        self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_SHAPE_INVALID")

    def test_top_level_record_count_valid_values_pass(self):
        for good in (0, 1, 7):
            with self.subTest(recordCount=good):
                root = self._valid_dir("topcount_ok")
                evidence = json.loads((root / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
                evidence["recordCount"] = good
                (root / EVIDENCE_FILENAME).write_text(json.dumps(evidence), encoding="utf-8")
                guard_manifest_data_root(root)
                shutil.rmtree(root)

    def test_metadata_record_count_validated(self):
        for bad in (True, -1, "1", 1.5):
            with self.subTest(recordCount=bad):
                root = self._valid_dir("metacount")
                evidence = json.loads((root / EVIDENCE_FILENAME).read_text(encoding="utf-8"))
                evidence["metadata"]["recordCount"] = bad
                (root / EVIDENCE_FILENAME).write_text(json.dumps(evidence), encoding="utf-8")
                self._assert_guard_fails(root, "ARTIFACT_EVIDENCE_SHAPE_INVALID")
                shutil.rmtree(root)

    def test_valid_intact_artifact_and_metadata_passes(self):
        guard_manifest_data_root(self._valid_dir("valid"))


class CliBuildArtifactTests(unittest.TestCase):
    def _run(self, argv):
        from pipelines import cli

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            code = cli.main(["rasid-pipelines", *argv])
        return code, out.getvalue(), err.getvalue()

    def test_build_artifact_rejects_caller_purpose_override(self):
        code, out, err = self._run(
            ["build-artifact", "--source-id", "afnd", "--dataset-path", "/x",
             "--out-root", "/y", "--manifest-out", "/z", "--dataset-version", "1",
             "--leakage-report-digest", "c" * 64, "--purpose", "kb"]
        )
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("unknown argument: --purpose", err)

    def test_build_artifact_missing_flags_usage_exit(self):
        code, out, err = self._run(["build-artifact"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")

    def test_build_artifact_fails_closed_on_missing_bytes(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        # Basename must match the committed AFND pin so the missing-file
        # branch (not the filename branch) is what fails closed.
        code, out, err = self._run(
            ["build-artifact", "--source-id", "afnd",
             "--dataset-path", str(base / "AFND.zip"),
             "--out-root", str(Path(tmp.name) / "o"),
             "--manifest-out", str(Path(tmp.name) / "m.json"),
             "--dataset-version", "1", "--leakage-report-digest", "c" * 64]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("BUILD_SOURCE_BYTES_UNREADABLE", err)

    def test_manifest_build_guard_blocks_tampered_artifact_dir(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        root = base / "data"
        root.mkdir()
        (root / "artifact.jsonl").write_bytes(b"forged\n")
        (root / EVIDENCE_FILENAME).write_text(
            json.dumps({"recordCount": 1, "artifact": {"file": ARTIFACT_FILENAME, "sha256": "a" * 64, "byteLength": 7}}),
            encoding="utf-8",
        )
        code, out, err = self._run(
            ["manifest-build", "--purpose", "kb", "--dataset-version", "v1",
             "--source-evidence", "s", "--schema-evidence", "s", "--processing-evidence", "s",
             "--config-evidence", "s", "--data-root", str(root),
             "--leakage-report-digest", "c" * 64, "--manifest-out", str(base / "m.json")]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("ARTIFACT_EVIDENCE_MISMATCH", err)
        self.assertFalse((base / "m.json").exists())

    def test_manifest_build_missing_evidence_fails_closed_no_manifest(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        root = base / "data"
        root.mkdir()
        (root / ARTIFACT_FILENAME).write_bytes(b"forged\n")
        code, out, err = self._run(
            ["manifest-build", "--purpose", "kb", "--dataset-version", "v1",
             "--source-evidence", "s", "--schema-evidence", "s", "--processing-evidence", "s",
             "--config-evidence", "s", "--data-root", str(root),
             "--leakage-report-digest", "c" * 64, "--manifest-out", str(base / "m.json")]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("ARTIFACT_EVIDENCE_FILE_MISSING", err)
        self.assertFalse((base / "m.json").exists())

    def test_legacy_manifest_path_still_works_for_plain_dirs(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        root = base / "data"
        root.mkdir()
        (root / "plain.bin").write_bytes(b"generic")
        code, out, err = self._run(
            ["manifest-build", "--purpose", "baseline", "--dataset-version", "v9",
             "--source-evidence", "s", "--schema-evidence", "s", "--processing-evidence", "s",
             "--config-evidence", "s", "--data-root", str(root),
             "--leakage-report-digest", "c" * 64, "--manifest-out", str(base / "m.json")]
        )
        self.assertEqual(code, 0)
        doc = json.loads((base / "m.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sorted(doc),
            ["datasetVersion", "evidence", "files", "leakageReportDigest", "purpose"],
        )


if __name__ == "__main__":
    unittest.main()
