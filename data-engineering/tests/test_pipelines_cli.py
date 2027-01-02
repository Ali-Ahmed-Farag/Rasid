"""DE-T-070: CLI behavior, exit codes, structured logs, and evidence."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipelines import cli  # noqa: E402
from pipelines.runlog import RunLogger, build_evidence  # noqa: E402


def _stdout_for(argv):
    out = io.StringIO()
    err = io.StringIO()
    with mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
        code = cli.main(["rasid-pipelines", *argv])
    return code, out.getvalue(), err.getvalue()


class RunLoggerTests(unittest.TestCase):
    def test_emits_json_lines_and_rejects_objects(self):
        stream = io.StringIO()
        logger = RunLogger(stream)
        logger.emit("test.event", count=2, reason="OK")
        record = json.loads(stream.getvalue())
        self.assertEqual(record, {"count": 2, "event": "test.event", "reason": "OK"})
        with self.assertRaises(ValueError):
            logger.emit("bad", payload={"x": 1})
        with self.assertRaises(ValueError):
            logger.emit("bad", score=float("nan"))

    def test_evidence_serializes_dates(self):
        from datetime import date

        evidence = build_evidence("x", "ok", day=date(2026, 1, 1))
        self.assertEqual(evidence["day"], "2026-01-01")
        self.assertEqual(evidence["schemaVersion"], 1)


class CliTests(unittest.TestCase):
    def _manifest(self, doc=None):
        doc = doc or {
            "purpose": "kb",
            "datasetVersion": "v1",
            "evidence": {
                "source": "source-registry:v1",
                "schema": "record-schema:v1",
                "processing": "scrub:v1",
                "config": "config/embeddings.json",
            },
            "files": {"a.bin": "a" * 64},
            "leakageReportDigest": "c" * 64,
        }
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "manifest.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def test_usage_errors_exit_2(self):
        for argv in (
            [],
            ["unknown"],
            ["verify-manifests"],
            ["verify-manifests", "--manifest", "/x"],
            ["verify-manifests", "--manifests-only", "--verify-data", "--manifest", "/x"],
            ["verify-manifests", "--manifests-only", "--data-root", "/x", "--manifest", "/x"],
            ["verify-manifests", "--manifests-only", "--calibration-report", "/x", "--manifest", "/x"],
            ["calibration-evaluate"],
            [
                "verify-manifests",
                "--verify-data",
                "--manifest",
                "/x",
                "--data-root",
                "/a",
                "--data-root",
                "/b",
            ],
            ["backfill"],
        ):
            with self.subTest(argv=argv):
                code, out, err = _stdout_for(argv)
                self.assertEqual(code, 2)
                self.assertEqual(out, "")

    def test_verify_manifests_only_success_outputs_json_evidence(self):
        path = self._manifest()
        code, out, err = _stdout_for(
            ["verify-manifests", "--manifests-only", "--manifest", str(path)]
        )
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["action"], "verify-manifests")
        self.assertEqual(payload["status"], "ok")
        self.assertIn("verify-manifests.ok", err)

    def test_verify_failure_exit_1_without_echoing_paths_or_content(self):
        code, out, err = _stdout_for(
            ["verify-manifests", "--manifests-only", "--manifest", "/no/such/manifest.json"]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("MANIFEST_UNREADABLE", err)

    def test_verify_data_requires_calibration_report_and_rejects_digest_override(self):
        code, out, err = _stdout_for(
            ["verify-manifests", "--verify-data", "--manifest", "/m", "--data-root", "/d"]
        )
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("--calibration-report", err)

        code, out, err = _stdout_for(
            [
                "verify-manifests",
                "--verify-data",
                "--manifest",
                "/m",
                "--data-root",
                "/d",
                "--calibration-report",
                "/r",
                "--approved-calibration-digest",
                "a" * 64,
            ]
        )
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("unknown argument: --approved-calibration-digest", err)

    def test_verify_data_uses_tracked_pin_and_fails_while_pending(self):
        import hashlib

        path = self._manifest()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        import json as _json

        data_root = Path(tmp.name) / "data"
        data_root.mkdir()
        doc = _json.loads(path.read_text(encoding="utf-8"))
        (data_root / "a.bin").write_bytes(b"x")
        doc["files"]["a.bin"] = hashlib.sha256(b"x").hexdigest()
        path.write_text(_json.dumps(doc), encoding="utf-8")
        from duplicates.approval import canonical_report_digest
        from duplicates.calibration import CALIBRATION_FRAMEWORK_VERSION
        from duplicates.config import (
            authoritative_embedding_config,
            authoritative_model_identity,
            authoritative_vector_size,
        )
        from duplicates.cosine import COSINE_ALGORITHM_VERSION
        from duplicates.engine import ENGINE_VERSION
        from duplicates.exact import NORMALIZATION_VERSION
        from duplicates.ngram import NGRAM_ALGORITHM_VERSION

        cfg = authoritative_embedding_config()
        report = {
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
        report_path = Path(tmp.name) / "report.json"
        report_path.write_text(_json.dumps(report), encoding="utf-8")
        code, out, err = _stdout_for(
            [
                "verify-manifests",
                "--verify-data",
                "--manifest",
                str(path),
                "--data-root",
                str(data_root),
                "--calibration-report",
                str(report_path),
            ]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("APPROVAL_PIN_PENDING", err)

        # Even a modified report cannot override the pending tracked pin.
        modified = dict(report, recall=0.96)
        (Path(tmp.name) / "modified.json").write_text(_json.dumps(modified), encoding="utf-8")
        code, out, err = _stdout_for(
            [
                "verify-manifests",
                "--verify-data",
                "--manifest",
                str(path),
                "--data-root",
                str(data_root),
                "--calibration-report",
                str(Path(tmp.name) / "modified.json"),
            ]
        )
        self.assertEqual(code, 1)
        self.assertIn("APPROVAL_PIN_PENDING", err)
        self.assertNotEqual(canonical_report_digest(report), canonical_report_digest(modified))

    def test_calibration_evaluate_outputs_content_free_report(self):
        from duplicates.calibration import CALIBRATION_FRAMEWORK_VERSION
        from duplicates.config import authoritative_embedding_config, authoritative_model_identity
        from duplicates.engine import ENGINE_VERSION, TEMPORARY_NEAR_DUPLICATE_THRESHOLD
        from duplicates.exact import NORMALIZATION_VERSION
        from duplicates.ngram import NGRAM_ALGORITHM_VERSION

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        calibration = {
            "calibrationVersion": CALIBRATION_FRAMEWORK_VERSION,
            "sampleId": "framework-fixture-only",
            "sampleVersion": "v0",
            "sourceProvenance": "synthetic framework CLI test; not genuine",
            "sampleAuthorized": True,
            "normalizationVersion": NORMALIZATION_VERSION,
            "ngramAlgorithmVersion": NGRAM_ALGORITHM_VERSION,
            "engineVersion": ENGINE_VERSION,
            "threshold": TEMPORARY_NEAR_DUPLICATE_THRESHOLD,
            "thresholdStatus": "temporary",
            "approved": False,
            "modelIdentity": authoritative_model_identity(authoritative_embedding_config()),
        }
        pairs = [
            {"pairId": "p1", "label": "duplicate", "textA": "hello", "textB": "HELLO"},
            {"pairId": "p2", "label": "non_duplicate", "textA": "hello", "textB": "unrelated"},
        ]
        cal_path = base / "calibration.json"
        pairs_path = base / "pairs.json"
        cal_path.write_text(json.dumps(calibration), encoding="utf-8")
        pairs_path.write_text(json.dumps(pairs), encoding="utf-8")
        code, out, err = _stdout_for(
            ["calibration-evaluate", "--calibration", str(cal_path), "--pairs", str(pairs_path)]
        )
        self.assertEqual(code, 0)
        report = json.loads(out)
        self.assertEqual(report["status"], "temporary_unapproved")
        self.assertEqual(report["pairCount"], 2)
        self.assertNotIn("hello", out)

    def test_pii_cases_delegates_to_existing_cli_contract(self):
        # Explicit paths keep this test independent of the working directory.
        contracts = Path(__file__).resolve().parents[1] / "contracts" / "pii"
        code, out, err = _stdout_for(
            [
                "pii-cases",
                "--json",
                "--patterns",
                str(contracts / "patterns.json"),
                "--cases",
                str(contracts / "cases.json"),
            ]
        )
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["failed"], 0)
        self.assertEqual(payload["patternsVersion"], "1.3.0")
        self.assertEqual(err, "")

    def test_pii_cases_requires_json(self):
        code, out, err = _stdout_for(["pii-cases"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")

    def test_backfill_requires_explicit_argument_and_env_config(self):
        code, out, err = _stdout_for(
            [
                "backfill",
                "--from",
                "2026-01-01",
                "--to",
                "2026-01-01",
                "--shorteners",
                "/x",
                "--shortener-version",
                "shorteners.v1",
            ]
        )
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("RASID_PIPELINES_SQL_CONNECTION", err)

    def test_backfill_invalid_date_exit_2(self):
        with mock.patch.dict("os.environ", {"RASID_PIPELINES_SQL_CONNECTION": "x"}):
            code, out, err = _stdout_for(
                [
                    "backfill",
                    "--from",
                    "2026-13-01",
                    "--to",
                    "2026-01-01",
                    "--shorteners",
                    "/x",
                    "--shortener-version",
                    "shorteners.v1",
                ]
            )
        self.assertEqual(code, 2)
        self.assertEqual(out, "")


class ToolkitCliTests(unittest.TestCase):
    def _data_root(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "data"
        root.mkdir()
        (root / "part.bin").write_bytes(b"payload")
        return tmp.name, root

    def _build_args(self, base, root, manifest_out):
        return [
            "manifest-build",
            "--purpose",
            "kb",
            "--dataset-version",
            "v1",
            "--source-evidence",
            "source-registry:v1",
            "--schema-evidence",
            "record-schema:v1",
            "--processing-evidence",
            "scrub:v1",
            "--config-evidence",
            "config/embeddings.json",
            "--data-root",
            str(root),
            "--leakage-report-digest",
            "c" * 64,
            "--manifest-out",
            str(manifest_out),
        ]

    def test_manifest_build_restore_verify_and_copy_version(self):
        base, root = self._data_root()
        manifest = Path(base) / "manifest.json"
        code, out, err = _stdout_for(self._build_args(base, root, manifest))
        self.assertEqual(code, 0)
        evidence = json.loads(out)
        self.assertEqual(evidence["action"], "write-manifest")
        self.assertEqual(evidence["versions"], ["kb:v1"])

        code, out, err = _stdout_for(
            ["restore-verify", "--manifest", str(manifest), "--restore-root", str(root)]
        )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["mode"], "hash-parity-only")

        target = Path(base) / "copy"
        code, out, err = _stdout_for(
            [
                "copy-version",
                "--manifest",
                str(manifest),
                "--source-root",
                str(root),
                "--target-root",
                str(target),
            ]
        )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["action"], "copy-version")

        (target / "part.bin").write_bytes(b"tampered")
        code, out, err = _stdout_for(
            ["restore-verify", "--manifest", str(manifest), "--restore-root", str(target)]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("RESTORE_HASH_MISMATCH", err)

    def test_manifest_build_usage_errors_exit_2(self):
        for argv in (
            ["manifest-build"],
            ["restore-verify", "--manifest", "/x"],
            ["copy-version", "--manifest", "/x", "--source-root", "/y"],
        ):
            with self.subTest(argv=argv):
                code, out, err = _stdout_for(argv)
                self.assertEqual(code, 2)
                self.assertEqual(out, "")

    def test_manifest_build_rejects_version_overwrite(self):
        base, root = self._data_root()
        first = Path(base) / "first.json"
        self.assertEqual(_stdout_for(self._build_args(base, root, first))[0], 0)
        second = Path(base) / "second.json"
        args = self._build_args(base, root, second) + ["--known-manifest", str(first)]
        args[args.index("c" * 64)] = "d" * 64
        code, out, err = _stdout_for(args)
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("VERSION_OVERWRITE", err)


class CleanCommandTests(unittest.TestCase):
    def test_clean_command_is_content_free_and_reports_only(self):
        from test_source_gate import complete_record

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        source_path = base / "source.json"
        records_path = base / "records.json"
        source_path.write_text(json.dumps(complete_record()), encoding="utf-8")
        records_path.write_text(
            json.dumps(
                [
                    {
                        "sourceType": "FactCheck",
                        "title": "Synthetic title",
                        "url": "https://example.org/fact-check",
                        "text": "اتصل على test@example.com أو ٠١٠١٢٣٤٥٦٧٨",
                        "category": "Scam",
                        "sourceName": "Synthetic Source",
                        "license": "Synthetic License Fixture",
                        "datasetVersion": "synthetic-v1",
                        "ingestedAt": "2026-12-26T00:00:00Z",
                        "purpose": "kb",
                    }
                ]
            ),
            encoding="utf-8",
        )
        code, out, err = _stdout_for(
            [
                "clean",
                "--source",
                str(source_path),
                "--purpose",
                "kb",
                "--records",
                str(records_path),
            ]
        )
        self.assertEqual(code, 0)
        payload = json.loads(out)
        # Content-free stdout invariant: reports only, never payloads.
        self.assertEqual(set(payload), {"qualityReport", "lineage"})
        self.assertEqual(payload["qualityReport"]["acceptedCount"], 1)
        self.assertEqual(payload["lineage"]["purpose"], "kb")
        self.assertNotIn("payloads", payload)
        self.assertNotIn("test@example.com", out)
        self.assertNotIn("test@example.com", err)
        self.assertNotIn("[EMAIL]", out)
        self.assertNotIn("Synthetic title", out)
        self.assertNotIn("اتصل على", out)
        # No destination file is written by the clean command.
        self.assertEqual(
            sorted(p.name for p in base.iterdir()), ["records.json", "source.json"]
        )

    def test_clean_command_rejected_source_exit_1_no_payloads(self):
        from test_source_gate import complete_record

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        source = complete_record()
        source["license"]["allowsUse"] = False
        source_path = base / "source.json"
        records_path = base / "records.json"
        source_path.write_text(json.dumps(source), encoding="utf-8")
        records_path.write_text("[]", encoding="utf-8")
        code, out, err = _stdout_for(
            [
                "clean",
                "--source",
                str(source_path),
                "--purpose",
                "kb",
                "--records",
                str(records_path),
            ]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("SOURCE_NOT_ELIGIBLE:REJECTED", err)

    def test_clean_command_output_is_deterministic_and_content_free_on_partial(self):
        from test_source_gate import complete_record

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        source_path = base / "source.json"
        records_path = base / "records.json"
        source_path.write_text(json.dumps(complete_record()), encoding="utf-8")
        good = {
            "sourceType": "FactCheck",
            "title": "Synthetic title",
            "url": "https://example.org/fact-check",
            "text": "اتصل على test@example.com",
            "category": "Scam",
            "sourceName": "Synthetic Source",
            "license": "Synthetic License Fixture",
            "datasetVersion": "synthetic-v1",
            "ingestedAt": "2026-12-26T00:00:00Z",
            "purpose": "kb",
        }
        wrong_purpose = dict(good, purpose="baseline", text="اتصل على test@example.com")
        records_path.write_text(
            json.dumps([good, wrong_purpose], ensure_ascii=False), encoding="utf-8"
        )
        argv = [
            "clean",
            "--source",
            str(source_path),
            "--purpose",
            "kb",
            "--records",
            str(records_path),
        ]
        code1, out1, err1 = _stdout_for(argv)
        code2, out2, err2 = _stdout_for(argv)
        self.assertEqual((code1, code2), (0, 0))
        # build_evidence carries no timestamps, so stdout is fully
        # deterministic for identical inputs.
        self.assertEqual(out1, out2)
        self.assertEqual(err1, err2)
        payload = json.loads(out1)
        self.assertEqual(set(payload), {"qualityReport", "lineage"})
        self.assertEqual(payload["qualityReport"]["acceptedCount"], 1)
        self.assertEqual(payload["qualityReport"]["rejectedCount"], 1)
        self.assertNotIn("test@example.com", out1 + err1)
        self.assertNotIn("[EMAIL]", out1)


if __name__ == "__main__":
    unittest.main()
