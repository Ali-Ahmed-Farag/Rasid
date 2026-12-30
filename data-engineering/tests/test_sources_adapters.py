"""DE-T-030 (1C.2 Subtask 4): approved-source adapter tests.

Every fixture is SYNTHETIC (temp zip/parquet stand-ins); none is
genuine acceptance data. These tests prove structural validation and
the fail-closed mapping block — not real-data acceptance.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sources.adapters as ad  # noqa: E402
from sources.adapters import (  # noqa: E402
    ADAPTERS,
    AdapterError,
    get_adapter,
    iter_afnd_payload_rows,
    iter_arafacts_payload_rows,
)


def build_afnd_fixture(base: Path, *, sources=3, records_per_source=2, total=None,
                       record=None, corrupt_wrapper=False):
    """Synthetic outer-zip containing nested zip with AFND layout."""
    inner = base / "inner.zip"
    with zipfile.ZipFile(inner, "w") as z:
        z.writestr(
            "AFND/sources.json",
            json.dumps({f"source_{i}": "credible" for i in range(1, sources + 1)}),
        )
        rec = record if record is not None else {"title": "Synthetic title", "text": "synthetic body", "published date": "2021-03-01"}
        for i in range(1, sources + 1):
            payload = {"articles": [dict(rec) for _ in range(records_per_source)]}
            if corrupt_wrapper:
                payload = {"rows": payload["articles"]}
            z.writestr(f"AFND/Dataset/source_{i}/scraped_articles.json", json.dumps(payload))
        z.writestr("AFND/README.md", "synthetic readme")
    outer = base / "AFND.zip"
    with zipfile.ZipFile(outer, "w") as z:
        z.write(inner, "67mhx6hhzd-1/AFND.zip")
    return outer


class AfndStructureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self._total = ad.AFND_EXPECTED_TOTAL
        self._sources = ad.AFND_EXPECTED_SOURCES

    def tearDown(self):
        ad.AFND_EXPECTED_TOTAL = self._total
        ad.AFND_EXPECTED_SOURCES = self._sources

    def test_valid_structure_passes_validation_then_mapping_block(self):
        ad.AFND_EXPECTED_TOTAL = 6
        ad.AFND_EXPECTED_SOURCES = 3
        fixture = build_afnd_fixture(self.base, sources=3, records_per_source=2)
        with self.assertRaises(AdapterError) as caught:
            list(iter_afnd_payload_rows(fixture))
        self.assertEqual(caught.exception.reason, "ADAPTER_MAPPING_APPROVAL_REQUIRED:afnd")

    def test_row_count_mismatch_fails_closed(self):
        ad.AFND_EXPECTED_TOTAL = 999
        ad.AFND_EXPECTED_SOURCES = 3
        fixture = build_afnd_fixture(self.base, sources=3, records_per_source=2)
        with self.assertRaises(AdapterError) as caught:
            list(iter_afnd_payload_rows(fixture))
        self.assertEqual(caught.exception.reason, "SOURCE_ROW_COUNT_MISMATCH")

    def test_uniform_record_schema_enforced(self):
        ad.AFND_EXPECTED_TOTAL = 6
        ad.AFND_EXPECTED_SOURCES = 3
        fixture = build_afnd_fixture(
            self.base, sources=3, records_per_source=2,
            record={"title": "t", "text": "x", "published date": "2021-03-01", "extra": "field"},
        )
        with self.assertRaises(AdapterError) as caught:
            list(iter_afnd_payload_rows(fixture))
        self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_MISMATCH")

    def test_missing_wrapper_key_fails_closed(self):
        ad.AFND_EXPECTED_TOTAL = 6
        ad.AFND_EXPECTED_SOURCES = 3
        fixture = build_afnd_fixture(self.base, sources=3, records_per_source=2, corrupt_wrapper=True)
        with self.assertRaises(AdapterError) as caught:
            list(iter_afnd_payload_rows(fixture))
        self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_MISMATCH")

    def test_non_zip_rejected(self):
        bad = self.base / "AFND.zip"
        bad.write_bytes(b"not a zip archive")
        with self.assertRaises(AdapterError) as caught:
            list(iter_afnd_payload_rows(bad))
        self.assertEqual(caught.exception.reason, "SOURCE_ARCHIVE_INVALID")

    def test_errors_never_echo_row_content(self):
        ad.AFND_EXPECTED_TOTAL = 6
        ad.AFND_EXPECTED_SOURCES = 3
        fixture = build_afnd_fixture(
            self.base, sources=3, records_per_source=2,
            record={"title": "SENTINEL-ROW-CONTENT", "text": "SENTINEL-ROW-CONTENT", "published date": "2021-03-01", "bad": 1},
        )
        with self.assertRaises(AdapterError) as caught:
            list(iter_afnd_payload_rows(fixture))
        self.assertNotIn("SENTINEL-ROW-CONTENT", str(caught.exception))
        self.assertNotIn("SENTINEL-ROW-CONTENT", caught.exception.reason)


class AraFactsAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_missing_parquet_dependency_fails_closed(self):
        import importlib.util

        if importlib.util.find_spec("pyarrow") is not None:
            self.skipTest("pyarrow present; dependency-absent path not applicable here")
        fixture = self.base / "train-00000-of-00001-09119bcab074e0b9.parquet"
        fixture.write_bytes(b"fake parquet bytes")
        with self.assertRaises(AdapterError) as caught:
            list(iter_arafacts_payload_rows(fixture))
        self.assertEqual(caught.exception.reason, "PARQUET_DEPENDENCY_UNAVAILABLE")

    def test_structured_rows_still_hit_named_mapping_block(self):
        # With a FAKE pyarrow standing in (synthetic rows only — NOT
        # real-data acceptance), structure passes and the NAMED mapping
        # block fires, content-free.
        import types

        fake_table = types.SimpleNamespace(
            to_pylist=lambda: [
                {c: "v" for c in ad.ARAFCTS_DOCUMENTED_COLUMNS}
                for _ in range(ad.ARAFCTS_EXPECTED_ROWS)
            ]
        )
        fake_parquet = types.SimpleNamespace(read_table=lambda _p: fake_table)
        fake_pyarrow = types.ModuleType("pyarrow")
        fake_pyarrow.parquet = fake_parquet
        fixture = self.base / "train-00000-of-00001-09119bcab074e0b9.parquet"
        fixture.write_bytes(b"synthetic stand-in")
        with mock.patch.dict(
            sys.modules, {"pyarrow": fake_pyarrow, "pyarrow.parquet": fake_parquet}
        ):
            with self.assertRaises(AdapterError) as caught:
                list(iter_arafacts_payload_rows(fixture))
        self.assertEqual(
            caught.exception.reason, "ADAPTER_MAPPING_APPROVAL_REQUIRED:arafacts"
        )

    def test_missing_required_columns_rejected_before_mapping(self):
        import types

        fake_table = types.SimpleNamespace(
            to_pylist=lambda: [{"claim": "v"}] * ad.ARAFCTS_EXPECTED_ROWS
        )
        fake_parquet = types.SimpleNamespace(read_table=lambda _p: fake_table)
        fake_pyarrow = types.ModuleType("pyarrow")
        fake_pyarrow.parquet = fake_parquet
        fixture = self.base / "train-00000-of-00001-09119bcab074e0b9.parquet"
        fixture.write_bytes(b"synthetic stand-in")
        with mock.patch.dict(
            sys.modules, {"pyarrow": fake_pyarrow, "pyarrow.parquet": fake_parquet}
        ):
            with self.assertRaises(AdapterError) as caught:
                list(iter_arafacts_payload_rows(fixture))
        self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_MISMATCH")

    def test_row_count_expected_matches_approval_evidence(self):
        self.assertEqual(ad.ARAFCTS_EXPECTED_ROWS, 6222)

    def test_documented_columns_cover_provenance_fields(self):
        self.assertTrue({"source", "source_url", "date", "normalized_label"} <= ad.ARAFCTS_DOCUMENTED_COLUMNS)


class AdapterRegistryTests(unittest.TestCase):
    def test_only_real_adapters_registered(self):
        self.assertEqual(sorted(ADAPTERS), ["afnd", "arafacts"])

    def test_unknown_adapter_fails_closed(self):
        with self.assertRaises(AdapterError) as caught:
            get_adapter("caller-chosen")
        self.assertEqual(caught.exception.reason, "ADAPTER_NOT_REGISTERED")
        with self.assertRaises(AdapterError):
            get_adapter(None)

    def test_payload_fields_match_nine_field_contract(self):
        self.assertEqual(
            set(ad.PAYLOAD_FIELDS),
            {
                "sourceType", "title", "url", "text", "category",
                "sourceName", "license", "datasetVersion", "ingestedAt",
            },
        )


if __name__ == "__main__":
    unittest.main()
