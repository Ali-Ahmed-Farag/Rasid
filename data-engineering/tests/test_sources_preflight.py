"""DE-T-030 (1C.5 Subtask C): preflight report tests. SYNTHETIC ONLY —
the real pinned parquet bytes are unavailable locally, so actual-value
verification remains UNVERIFIED; these fixtures prove report mechanics
and content-safety of the tool itself.
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sources.preflight import (  # noqa: E402
    PreflightError,
    arafacts_source_preflight,
)

try:
    import pyarrow as _real_pa
    import pyarrow.parquet as _real_pq
except ImportError:  # real pyarrow is exercised only where installed (CI)
    _real_pa = None
    _real_pq = None

REV = "a33b6be24c79b6df9b472ee1bbc57bf9a40b4917"


def fake_pyarrow(rows):
    table = types.SimpleNamespace(
        num_rows=len(rows),
        schema=[types.SimpleNamespace(name=c, type="string") for c in (rows[0] if rows else {})],
        column=lambda name: types.SimpleNamespace(
            to_pylist=lambda: [r.get(name) for r in rows]
        ),
    )
    pq = types.SimpleNamespace(read_table=lambda _p: table)
    mod = types.ModuleType("pyarrow")
    mod.parquet = pq
    return mod, pq


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.rows = [
            {"claim": "SENTINEL-CLAIM-TEXT " + "x" * 200,
             "description": "SENTINEL-DESC",
             "source_url": "https://example.org/SENTINEL",
             "normalized_label": "False",
             "normalized_category": "Finance",
             "claim_type": 0},
            {"claim": "SENTINEL-CLAIM-TEXT second",
             "description": "SENTINEL-DESC",
             "source_url": "https://example.org/SENTINEL2",
             "normalized_label": "Sarcasm",
             "normalized_category": "Politics",
             "claim_type": 1},
        ]
        self.file = self.base / "train-00000-of-00001-09119bcab074e0b9.parquet"
        self.file.write_bytes(b"synthetic stand-in bytes")
        self.sha = hashlib.sha256(self.file.read_bytes()).hexdigest()

    def _run(self, **kwargs):
        mod, pq = fake_pyarrow(self.rows)
        with mock.patch.dict(sys.modules, {"pyarrow": mod, "pyarrow.parquet": pq}):
            return arafacts_source_preflight(self.file, **kwargs)

    def test_report_fields_content_free(self):
        import json

        report = self._run(expected_sha256=self.sha, expected_revision=REV, declared_revision=REV)
        text = json.dumps(report, ensure_ascii=False)
        self.assertNotIn("SENTINEL", text)  # no claim/url values
        self.assertEqual(report["rowCount"], 2)
        self.assertTrue(report["pinMatch"])
        self.assertTrue(report["revisionMatch"])
        self.assertEqual(report["fileSha256"], self.sha)
        self.assertEqual(report["labelValues"], {"'False'": 1, "'Sarcasm'": 1})
        self.assertEqual(report["categoryValues"], {"'Finance'": 1, "'Politics'": 1})
        self.assertEqual(report["modalityValues"], {"0": 1, "1": 1})
        self.assertEqual(report["valueVerificationStatus"], "UNVERIFIED_UNTIL_ACQUISITION")
        self.assertIn("claim", report["schema"])

    def test_pin_mismatch_reported(self):
        report = self._run(expected_sha256="b" * 64)
        self.assertFalse(report["pinMatch"])

    def test_long_values_not_echoed(self):
        self.rows[0]["normalized_category"] = "y" * 500
        import json

        report = self._run()
        self.assertIn("<value-too-long>", json.dumps(report))
        self.assertNotIn("y" * 500, json.dumps(report))

    def test_missing_columns_reject(self):
        bad = [{k: v for k, v in row.items() if k != "normalized_label"} for row in self.rows]
        mod, pq = fake_pyarrow(bad)
        with mock.patch.dict(sys.modules, {"pyarrow": mod, "pyarrow.parquet": pq}):
            with self.assertRaises(PreflightError) as caught:
                arafacts_source_preflight(self.file)
        self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_MISMATCH")

    def test_unreadable_fails_closed(self):
        mod, pq = fake_pyarrow(self.rows)
        with mock.patch.dict(sys.modules, {"pyarrow": mod, "pyarrow.parquet": pq}):
            with self.assertRaises(PreflightError) as caught:
                arafacts_source_preflight(self.base / "missing.parquet")
        self.assertEqual(caught.exception.reason, "SOURCE_BYTES_UNREADABLE")


@unittest.skipUnless(
    _real_pa is not None, "real pyarrow unavailable; install pyarrow==17.0.0 to run"
)
class RealPreflightTests(unittest.TestCase):
    """Genuine pyarrow exercise of arafacts_source_preflight (no fakes).

    Writes a tiny synthetic Parquet fixture with the real library and
    drives the public preflight path with its correct SHA-256. Without
    real pyarrow installed this class skips and must not be counted as
    coverage; CI de-pii-tests installs the pinned pyarrow==17.0.0.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.rows = [
            {"claim": "synthetic claim one",
             "description": "synthetic description one",
             "source_url": "https://example.org/one",
             "normalized_label": "False",
             "normalized_category": "Finance",
             "claim_type": 0},
            {"claim": "synthetic claim two",
             "description": "synthetic description two",
             "source_url": "https://example.org/two",
             "normalized_label": "Sarcasm",
             "normalized_category": "Politics",
             "claim_type": 1},
        ]
        self.file = self.base / "train-00000-of-00001-09119bcab074e0b9.parquet"
        _real_pq.write_table(
            _real_pa.Table.from_pylist(self.rows), str(self.file)
        )
        self.sha = hashlib.sha256(self.file.read_bytes()).hexdigest()

    def test_real_report_schema_and_pin_match(self):
        report = arafacts_source_preflight(self.file, expected_sha256=self.sha)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["rowCount"], 2)
        self.assertTrue(report["pinMatch"])
        self.assertEqual(report["fileSha256"], self.sha)
        self.assertEqual(
            report["schema"],
            {
                "claim": "string",
                "claim_type": "int64",
                "description": "string",
                "normalized_category": "string",
                "normalized_label": "string",
                "source_url": "string",
            },
        )
        self.assertEqual(report["labelValues"], {"'False'": 1, "'Sarcasm'": 1})
        self.assertEqual(report["modalityValues"], {"0": 1, "1": 1})

    def test_real_hash_mismatch_reported(self):
        report = arafacts_source_preflight(self.file, expected_sha256="0" * 64)
        self.assertFalse(report["pinMatch"])

    def test_real_corrupt_bytes_fail_closed(self):
        corrupt = self.base / "corrupt.parquet"
        corrupt.write_bytes(b"not a parquet file")
        with self.assertRaises(PreflightError) as caught:
            arafacts_source_preflight(corrupt)
        self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_MISMATCH")


if __name__ == "__main__":
    unittest.main()
