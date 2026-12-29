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

    def test_verify_data_requires_data_root_and_fails_closed_on_overlap(self):
        path = self._manifest()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "a.bin").write_bytes(b"x")
        code, out, err = _stdout_for(
            ["verify-manifests", "--verify-data", "--manifest", str(path), "--data-root", tmp.name]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("DATA_HASH_MISMATCH", err)

    def test_verify_data_hash_match_still_fails_closed_on_content_overlap(self):
        import hashlib

        path = self._manifest()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        import json as _json

        doc = _json.loads(path.read_text(encoding="utf-8"))
        (Path(tmp.name) / "a.bin").write_bytes(b"x")
        doc["files"]["a.bin"] = hashlib.sha256(b"x").hexdigest()
        path.write_text(_json.dumps(doc), encoding="utf-8")
        code, out, err = _stdout_for(
            ["verify-manifests", "--verify-data", "--manifest", str(path), "--data-root", tmp.name]
        )
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("CONTENT_OVERLAP_UNVERIFIED", err)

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
        self.assertEqual(payload["patternsVersion"], "1.2.0")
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


if __name__ == "__main__":
    unittest.main()
