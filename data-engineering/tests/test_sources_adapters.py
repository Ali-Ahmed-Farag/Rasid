"""DE-T-030 (1C.2/1C.4 Subtask 4): approved-source adapter tests.

Every fixture is SYNTHETIC (temp zip/parquet stand-ins via injected fake
readers); none is genuine acceptance data. These tests prove structural
validation, the approved DE-owned mapping decisions, and the named
DS-blocked mapping failures — not real-data acceptance.
"""

from __future__ import annotations

import json
import sys
import tempfile
import types
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sources.adapters as ad  # noqa: E402
from cleaning.baseline import BASELINE_FIELDS  # noqa: E402
from qdrant.payload import validate_payload  # noqa: E402
from sources.adapters import (  # noqa: E402
    ADAPTERS,
    AdapterError,
    get_adapter,
)
from test_qdrant_payload import valid_payload  # noqa: E402

SYN_BASE_PAYLOAD = valid_payload("FactCheck")


def build_afnd_fixture(base: Path, *, sources=3, records_per_source=2,
                       record=None, corrupt_wrapper=False, labels=None):
    """Synthetic outer-zip containing nested zip with AFND layout."""
    inner = base / "inner.zip"
    label_map = labels or {f"source_{i}": "credible" for i in range(1, sources + 1)}
    with zipfile.ZipFile(inner, "w") as z:
        z.writestr("AFND/sources.json", json.dumps(label_map))
        rec = record if record is not None else {
            "title": "Synthetic title",
            "text": "synthetic body",
            "published date": "2021-03-01",
        }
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

    def _patch_counts(self, total, sources):
        ad.AFND_EXPECTED_TOTAL = total
        ad.AFND_EXPECTED_SOURCES = sources

    def test_valid_structure_yields_baseline_records_with_inherited_labels(self):
        self._patch_counts(6, 3)
        labels = {"source_1": "credible", "source_2": "not credible", "source_3": "undecided"}
        inner = self.base / "inner.zip"
        with zipfile.ZipFile(inner, "w") as z:
            z.writestr("AFND/sources.json", json.dumps(labels))
            for name in sorted(labels):
                z.writestr(
                    f"AFND/Dataset/{name}/scraped_articles.json",
                    json.dumps({"articles": [
                        {"title": "Synthetic title A", "text": "synthetic body A",
                         "published date": "2021-03-01T10:00:00"},
                        {"title": "Synthetic title B", "text": "synthetic body B",
                         "published date": "2021-03-02T10:00:00"},
                    ]}),
                )
            z.writestr("AFND/README.md", "synthetic readme")
        outer = self.base / "AFND.zip"
        with zipfile.ZipFile(outer, "w") as z:
            z.write(inner, "67mhx6hhzd-1/AFND.zip")
        stats: dict = {}
        records = list(ad.iter_afnd_baseline_records(outer, stats))
        self.assertEqual(len(records), 6)
        # All three labels preserved exactly; nothing dropped or mapped.
        self.assertEqual(
            {r["label"] for r in records}, {"credible", "not credible", "undecided"}
        )
        # Deterministic order: source_1, source_2, source_3; file order within.
        self.assertEqual([r["sourceId"] for r in records], [f"source_{i}" for i in (1, 1, 2, 2, 3, 3)])
        for r in records:
            self.assertEqual(set(r), set(BASELINE_FIELDS))
            self.assertNotIn("url", r)
            self.assertNotIn("ingestedAt", r)
            self.assertNotIn("category", r)
            self.assertNotIn("sourceType", r)
            self.assertEqual(r["labelScope"], ad.BASELINE_LABEL_SCOPE)
        self.assertEqual(stats["afnd_included"], 6)
        self.assertEqual(stats["afnd_label_credible"], 2)
        self.assertEqual(stats["afnd_label_not_credible"], 2)
        self.assertEqual(stats["afnd_label_undecided"], 2)

    def test_uneven_class_sizes_never_balanced(self):
        self._patch_counts(6, 2)
        labels = {"source_1": "undecided", "source_2": "credible"}
        counts = {"source_1": 5, "source_2": 1}
        inner = self.base / "inner.zip"
        with zipfile.ZipFile(inner, "w") as z:
            z.writestr("AFND/sources.json", json.dumps(labels))
            for name, n in counts.items():
                z.writestr(
                    f"AFND/Dataset/{name}/scraped_articles.json",
                    json.dumps({"articles": [
                        {"title": "Synthetic title", "text": "synthetic body",
                         "published date": "2021-03-01"} for _ in range(n)
                    ]}),
                )
        outer = self.base / "AFND.zip"
        with zipfile.ZipFile(outer, "w") as z:
            z.write(inner, "67mhx6hhzd-1/AFND.zip")
        stats = {}
        records = list(ad.iter_afnd_baseline_records(outer, stats))
        self.assertEqual(stats["afnd_label_undecided"], 5)
        self.assertEqual(stats["afnd_label_credible"], 1)
        self.assertEqual(len(records), 6)

    def test_row_count_mismatch_fails_closed(self):
        self._patch_counts(999, 3)
        fixture = build_afnd_fixture(self.base, sources=3, records_per_source=2)
        with self.assertRaises(AdapterError) as caught:
            list(ad.iter_afnd_baseline_records(fixture))
        self.assertEqual(caught.exception.reason, "SOURCE_ROW_COUNT_MISMATCH")

    def test_uniform_record_schema_enforced(self):
        self._patch_counts(6, 3)
        fixture = build_afnd_fixture(
            self.base, sources=3, records_per_source=2,
            record={"title": "t", "text": "x", "published date": "2021-03-01", "extra": "field"},
        )
        with self.assertRaises(AdapterError) as caught:
            list(ad.iter_afnd_baseline_records(fixture))
        self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_MISMATCH")

    def test_unknown_source_label_rejected(self):
        self._patch_counts(2, 1)
        fixture = build_afnd_fixture(
            self.base, sources=1, records_per_source=2,
            labels={"source_1": "misinformation"},
        )
        with self.assertRaises(AdapterError) as caught:
            list(ad.iter_afnd_baseline_records(fixture))
        self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_MISMATCH")

    def test_empty_title_record_fails_closed_no_drop(self):
        self._patch_counts(1, 1)
        fixture = build_afnd_fixture(
            self.base, sources=1, records_per_source=1,
            record={"title": "   ", "text": "x", "published date": "2021-03-01"},
        )
        with self.assertRaises(AdapterError) as caught:
            list(ad.iter_afnd_baseline_records(fixture))
        self.assertEqual(caught.exception.reason, "AFND_RECORD_INVALID")

    def test_unparseable_published_date_fails_closed(self):
        self._patch_counts(1, 1)
        fixture = build_afnd_fixture(
            self.base, sources=1, records_per_source=1,
            record={"title": "t", "text": "x", "published date": "not-a-date"},
        )
        with self.assertRaises(AdapterError) as caught:
            list(ad.iter_afnd_baseline_records(fixture))
        self.assertEqual(caught.exception.reason, "AFND_PUBLISHEDAT_INVALID")

    def test_missing_wrapper_key_fails_closed(self):
        self._patch_counts(6, 3)
        fixture = build_afnd_fixture(self.base, sources=3, records_per_source=2, corrupt_wrapper=True)
        with self.assertRaises(AdapterError) as caught:
            list(ad.iter_afnd_baseline_records(fixture))
        self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_MISMATCH")

    def test_non_zip_rejected(self):
        bad = self.base / "AFND.zip"
        bad.write_bytes(b"not a zip archive")
        with self.assertRaises(AdapterError) as caught:
            list(ad.iter_afnd_baseline_records(bad))
        self.assertEqual(caught.exception.reason, "SOURCE_ARCHIVE_INVALID")

    def test_errors_never_echo_row_content(self):
        self._patch_counts(6, 3)
        fixture = build_afnd_fixture(
            self.base, sources=3, records_per_source=2,
            record={"title": "SENTINEL-ROW-CONTENT", "text": "SENTINEL-ROW-CONTENT",
                    "published date": "2021-03-01", "bad": 1},
        )
        with self.assertRaises(AdapterError) as caught:
            list(ad.iter_afnd_baseline_records(fixture))
        self.assertNotIn("SENTINEL-ROW-CONTENT", str(caught.exception))
        self.assertNotIn("SENTINEL-ROW-CONTENT", caught.exception.reason)


class AraFactsAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def _fake_parquet(self, rows):
        fake_table = types.SimpleNamespace(to_pylist=lambda: rows)
        fake_parquet = types.SimpleNamespace(read_table=lambda _p: fake_table)
        fake_pyarrow = types.ModuleType("pyarrow")
        fake_pyarrow.parquet = fake_parquet
        return fake_pyarrow, fake_parquet

    def _ara_row(self, **overrides):
        row = {c: "v" for c in ad.ARAFCTS_DOCUMENTED_COLUMNS}
        row.update({
            "claim": "Synthetic claim text",
            "source_url": "https://example.org/fact-check",
            "source": "Misbar",
            "normalized_category": "v",
            "claim_type": 0,
        })
        row.update(overrides)
        return row

    def test_source_type_is_an_allowed_payload_enum_member(self):
        candidate = dict(SYN_BASE_PAYLOAD, sourceType=ad.ARAFCTS_SOURCE_TYPE)
        self.assertEqual(validate_payload(candidate)["sourceType"], "FactCheck")

    def test_missing_parquet_dependency_fails_closed(self):
        import importlib.util

        if importlib.util.find_spec("pyarrow") is not None:
            self.skipTest("pyarrow present; dependency-absent path not applicable here")
        fixture = self.base / "train-00000-of-00001-09119bcab074e0b9.parquet"
        fixture.write_bytes(b"fake parquet bytes")
        with self.assertRaises(AdapterError) as caught:
            list(ad.iter_arafacts_payload_rows(fixture))
        self.assertEqual(caught.exception.reason, "PARQUET_DEPENDENCY_UNAVAILABLE")

    def test_claim_type_policy_text_in_modalities_excluded_unknown_rejected(self):
        self.assertEqual(ad.arafacts_claim_type_class(0), "text")
        self.assertEqual(ad.arafacts_claim_type_class(1), "excluded_modality")
        self.assertEqual(ad.arafacts_claim_type_class(2), "excluded_modality")
        for unknown in (3, -1, "0", None, True):
            with self.subTest(claim_type=unknown):
                with self.assertRaises(AdapterError) as caught:
                    ad.arafacts_claim_type_class(unknown)
                self.assertEqual(caught.exception.reason, "ARAFCTS_CLAIM_TYPE_UNKNOWN")

    def test_title_limit_exact_boundary_and_reject_never_truncate(self):
        fields = ad.arafacts_payload_fields(
            self._ara_row(claim="x" * 300),
            "a33b6be24c79b6df9b472ee1bbc57bf9a40b4917",
            {"acquiredAt": "2026-12-30"},
        )
        self.assertEqual(len(fields["title"]), 300)
        with self.assertRaises(AdapterError) as caught:
            ad.arafacts_payload_fields(
                self._ara_row(claim="x" * 301), "rev", {"acquiredAt": "2026-12-30"}
            )
        self.assertEqual(caught.exception.reason, "ARAFCTS_TITLE_LIMIT_EXCEEDED")

    def test_acquisition_timestamp_required_never_wall_clock_or_claim_date(self):
        row = self._ara_row(date="2021-03-01")
        for acquisition in (None, {"acquiredAt": None}, {"acquiredAt": ""}):
            with self.subTest(acquisition=acquisition):
                with self.assertRaises(AdapterError) as caught:
                    ad.arafacts_payload_fields(row, "rev", acquisition)
                self.assertEqual(
                    caught.exception.reason, "SOURCE_ACQUISITION_METADATA_MISSING"
                )
        fields = ad.arafacts_payload_fields(row, "rev", {"acquiredAt": "2026-12-30"})
        # Derived ONLY from the stored acquisition date, never the claim date.
        self.assertEqual(fields["ingestedAt"], "2026-12-30T00:00:00Z")
        self.assertNotEqual(fields["ingestedAt"], row["date"])
        # datasetVersion is the committed pin value, deterministic.
        self.assertEqual(fields["datasetVersion"], "rev")
        self.assertEqual(fields["license"], "CC BY-NC 4.0")
        self.assertEqual(fields["url"], "https://example.org/fact-check")
        self.assertEqual(fields["sourceName"], "Misbar")

    def _drive_iteration(self, rows, *, acquisition, version="rev"):
        fake_pyarrow, fake_parquet = self._fake_parquet(rows)
        fixture = self.base / "train-00000-of-00001-09119bcab074e0b9.parquet"
        fixture.write_bytes(b"synthetic stand-in")
        with mock.patch.dict(
            sys.modules, {"pyarrow": fake_pyarrow, "pyarrow.parquet": fake_parquet}
        ):
            return list(
                ad.iter_arafacts_payload_rows(fixture, {}, acquisition, version)
            )

    def test_ds_blocked_slots_unset_fail_closed_after_approved_validation(self):
        self.assertIsNone(ad.ARAFCTS_CATEGORY_MAPPING)
        self.assertIsNone(ad.ARAFCTS_TEXT_SOURCE_FIELD)
        rows = [self._ara_row() for _ in range(ad.ARAFCTS_EXPECTED_ROWS)]
        with self.assertRaises(AdapterError) as caught:
            self._drive_iteration(rows, acquisition={"acquiredAt": "2026-12-30"})
        self.assertEqual(
            caught.exception.reason, "ADAPTER_MAPPING_APPROVAL_REQUIRED:arafacts"
        )

    def test_unknown_claim_type_blocks_before_mapping_check(self):
        rows = [self._ara_row(claim_type=7) for _ in range(ad.ARAFCTS_EXPECTED_ROWS)]
        with self.assertRaises(AdapterError) as caught:
            self._drive_iteration(rows, acquisition={"acquiredAt": "2026-12-30"})
        self.assertEqual(caught.exception.reason, "ARAFCTS_CLAIM_TYPE_UNKNOWN")

    def test_missing_acquisition_blocks_before_mapping_check(self):
        rows = [self._ara_row() for _ in range(ad.ARAFCTS_EXPECTED_ROWS)]
        with self.assertRaises(AdapterError) as caught:
            self._drive_iteration(rows, acquisition={"acquiredAt": None})
        self.assertEqual(
            caught.exception.reason, "SOURCE_ACQUISITION_METADATA_MISSING"
        )

    def test_documented_columns_cover_provenance_fields(self):
        self.assertTrue(
            {"source", "source_url", "date", "normalized_label",
             "normalized_category", "claim_type"} <= ad.ARAFCTS_DOCUMENTED_COLUMNS
        )

    def test_row_count_expected_matches_approval_evidence(self):
        self.assertEqual(ad.ARAFCTS_EXPECTED_ROWS, 6222)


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

    def test_afnd_baseline_is_not_the_payload_contract(self):
        self.assertNotIn("url", BASELINE_FIELDS)
        self.assertNotIn("category", BASELINE_FIELDS)
        self.assertNotIn("sourceType", BASELINE_FIELDS)
        self.assertIn("publishedAt", BASELINE_FIELDS)
        self.assertIn("label", BASELINE_FIELDS)


if __name__ == "__main__":
    unittest.main()
