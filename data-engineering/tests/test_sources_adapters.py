"""DE-T-030 (1C.2/1C.4/1C.5): approved-source adapter tests.

Every fixture is SYNTHETIC (temp zip / injected fake-parquet stand-ins);
none is genuine acceptance data. These tests prove structural
validation, the DS-approved semantic mappings, and fail-closed behavior
— NOT real-data acceptance (pinned bytes remain UNVERIFIED until
acquisition).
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
sys.path.insert(0, str(Path(__file__).resolve().parent))

import sources.adapters as ad  # noqa: E402
from cleaning.baseline import BASELINE_FIELDS  # noqa: E402
from qdrant.payload import validate_payload  # noqa: E402
from sources.adapters import (  # noqa: E402
    ADAPTERS,
    AdapterError,
    get_adapter,
)
from test_qdrant_payload import valid_payload  # noqa: E402

try:
    import pyarrow as _real_pa
    import pyarrow.parquet as _real_pq
except ImportError:  # real pyarrow is exercised only where installed (CI)
    _real_pa = None
    _real_pq = None

SYN_BASE_PAYLOAD = valid_payload("FactCheck")
REV = "a33b6be24c79b6df9b472ee1bbc57bf9a40b4917"
ACQ = {"acquiredAt": "2026-12-30"}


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
        self.assertEqual(
            {r["label"] for r in records}, {"credible", "not credible", "undecided"}
        )
        self.assertEqual([r["sourceId"] for r in records], [f"source_{i}" for i in (1, 1, 2, 2, 3, 3)])
        for r in records:
            self.assertEqual(set(r), set(BASELINE_FIELDS))
            self.assertNotIn("url", r)
            self.assertNotIn("ingestedAt", r)
            self.assertNotIn("category", r)
            self.assertNotIn("sourceType", r)
            self.assertEqual(r["labelScope"], "source")  # DS-approved constant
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


class AraFactsMappingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self._fraud = ad.ARAFCTS_INDEPENDENT_FRAUD_INDICATORS

    def tearDown(self):
        ad.ARAFCTS_INDEPENDENT_FRAUD_INDICATORS = self._fraud

    def _fake_parquet(self, rows):
        fake_table = types.SimpleNamespace(
            to_pylist=lambda: rows,
            num_rows=len(rows),
            column=lambda name: types.SimpleNamespace(to_pylist=lambda: [r.get(name) for r in rows]),
            schema=[types.SimpleNamespace(name=c, type="string") for c in (rows[0] if rows else {})],
        )
        fake_parquet = types.SimpleNamespace(read_table=lambda _p: fake_table)
        fake_pyarrow = types.ModuleType("pyarrow")
        fake_pyarrow.parquet = fake_parquet
        return fake_pyarrow, fake_parquet

    def _ara_row(self, claim_id="C1", **overrides):
        row = {c: "v" for c in ad.ARAFCTS_DOCUMENTED_COLUMNS}
        row.update({
            "ClaimID": claim_id,
            "claim": "Synthetic claim text",
            "description": "Synthetic claim description",
            "source": "Misbar",
            "source_url": "https://example.org/fact-check",
            "normalized_label": "False",
            "normalized_category": "Finance",
            "source_label": "باطل",
            "claim_type": 0,
        })
        row.update(overrides)
        return row

    def _drive(self, rows, *, acquisition=ACQ, metadata=None, stats=None):
        if stats is None:
            stats = {}
        fake_pyarrow, fake_parquet = self._fake_parquet(rows)
        fixture = self.base / "train-00000-of-00001-09119bcab074e0b9.parquet"
        fixture.write_bytes(b"synthetic stand-in")
        # Patch expected rows to the fixture size for iteration tests.
        original = ad.ARAFCTS_EXPECTED_ROWS
        ad.ARAFCTS_EXPECTED_ROWS = len(rows)
        self.addCleanup(setattr, ad, "ARAFCTS_EXPECTED_ROWS", original)
        with mock.patch.dict(
            sys.modules, {"pyarrow": fake_pyarrow, "pyarrow.parquet": fake_parquet}
        ):
            return list(
                ad.iter_arafacts_payload_rows(fixture, stats, acquisition, REV, metadata)
            )

    def test_claim_to_title_and_description_to_text(self):
        out = self._drive([self._ara_row()])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["title"], "Synthetic claim text")
        self.assertEqual(out[0]["text"], "Synthetic claim description")
        self.assertNotIn("AraFacts_content", json.dumps(out[0]))
        self.assertEqual(out[0]["sourceType"], "FactCheck")
        self.assertEqual(out[0]["url"], "https://example.org/fact-check")
        self.assertEqual(out[0]["datasetVersion"], REV)
        self.assertEqual(out[0]["ingestedAt"], "2026-12-30T00:00:00Z")

    def test_factual_label_mapping(self):
        rows = [
            self._ara_row("C1", normalized_label="False"),
            self._ara_row("C2", normalized_label="Partly-False"),
            self._ara_row("C3", normalized_label="Partly-false"),
            self._ara_row("C4", normalized_label="True"),
        ]
        stats = {}
        out = self._drive(rows, stats=stats)
        self.assertEqual([r["category"] for r in out], ["Misinformation"] * 3 + ["Normal"])
        self.assertNotIn("Scam", {r["category"] for r in out})

    def test_sarcasm_excluded_deterministically_and_counted(self):
        rows = [
            self._ara_row("C1", normalized_label="Sarcasm"),
            self._ara_row("C2", normalized_label="False"),
        ]
        stats = {}
        out = self._drive(rows, stats=stats)
        self.assertEqual([r["title"] for r in out], ["Synthetic claim text"])
        self.assertEqual(len(out), 1)
        self.assertEqual(stats["arafacts_excluded_sarcasm"], 1)
        self.assertEqual(stats["arafacts_included_text"], 1)

    def test_unknown_or_missing_label_rejects_build(self):
        for bad in ("Partly-True", "", None, 42):
            with self.subTest(label=bad):
                rows = [self._ara_row(normalized_label=bad)]
                with self.assertRaises(AdapterError) as caught:
                    self._drive(rows)
                self.assertIn(
                    caught.exception.reason, {"ARAFCTS_LABEL_UNKNOWN", "ARAFCTS_LABEL_INVALID"}
                )

    def test_topical_categories_never_mapped_into_payload(self):
        rows = [self._ara_row(normalized_category="Politics", normalized_label="False")]
        out = self._drive(rows)
        self.assertEqual(out[0]["category"], "Misinformation")  # from label, not topic
        self.assertNotIn("normalized_category", out[0])
        self.assertNotIn("Politics", json.dumps(out[0]))

    def test_metadata_preserves_topical_and_factual_values_unmapped(self):
        metadata: list = []
        stats = {}
        rows = [
            self._ara_row("C1", normalized_label="Partly-False", normalized_category="Health"),
            self._ara_row("C2", normalized_label="True", normalized_category="Politics"),
        ]
        out = self._drive(rows, metadata=metadata, stats=stats)
        self.assertEqual(len(out), 2)
        self.assertEqual(len(metadata), 2)
        self.assertEqual(metadata[0], {
            "claimId": "C1", "normalizedLabel": "Partly-False",
            "normalizedCategory": "Health", "sourceLabel": "باطل",
        })
        self.assertEqual(metadata[1]["normalizedCategory"], "Politics")
        # association order matches emitted payload order
        self.assertEqual([m["claimId"] for m in metadata], ["C1", "C2"])

    def test_claim_id_uniqueness_required_for_stable_association(self):
        with self.assertRaises(AdapterError) as caught:
            self._drive([self._ara_row("DUP"), self._ara_row("DUP")])
        self.assertEqual(caught.exception.reason, "ARAFCTS_METADATA_ID_INVALID")

    def test_missing_claim_id_rejects_build(self):
        with self.assertRaises(AdapterError) as caught:
            self._drive([self._ara_row(claim_id="   ")])
        self.assertEqual(caught.exception.reason, "ARAFCTS_METADATA_ID_INVALID")

    def test_modality_policy_zero_included_one_two_excluded(self):
        rows = [
            self._ara_row("C0", claim_type=0),
            self._ara_row("C1", claim_type=1),
            self._ara_row("C2", claim_type=2),
        ]
        stats = {}
        out = self._drive(rows, stats=stats)
        self.assertEqual(len(out), 1)
        self.assertEqual(stats["arafacts_excluded_modality"], 2)
        self.assertEqual(stats["arafacts_included_text"], 1)

    def test_unknown_or_missing_claim_type_rejects_build(self):
        for bad in (3, None, "0"):
            with self.subTest(claim_type=bad):
                with self.assertRaises(AdapterError) as caught:
                    self._drive([self._ara_row(claim_type=bad)])
                self.assertEqual(caught.exception.reason, "ARAFCTS_CLAIM_TYPE_UNKNOWN")

    def test_no_independent_fraud_indicator_in_approved_schema(self):
        # Documented reality: the approved field list has NO fraud
        # indicator column; True -> Normal therefore applies.
        self.assertEqual(self._fraud, frozenset())
        out = self._drive([self._ara_row("C1", normalized_label="True")])
        self.assertEqual(out[0]["category"], "Normal")

    def test_future_fraud_indicator_presence_fails_closed(self):
        ad.ARAFCTS_INDEPENDENT_FRAUD_INDICATORS = frozenset({"claim"})
        with self.assertRaises(AdapterError) as caught:
            self._drive([self._ara_row("C1", normalized_label="True", claim="Suspicious")])
        self.assertEqual(caught.exception.reason, "ARAFCTS_FRAUD_INDICATOR_PRESENT")

    def test_missing_description_rejects_build(self):
        with self.assertRaises(AdapterError) as caught:
            self._drive([self._ara_row(description="   ")])
        self.assertEqual(caught.exception.reason, "ARAFCTS_TEXT_INVALID")

    def test_title_limit_boundary_and_no_truncation(self):
        out = self._drive([self._ara_row(claim="x" * 300)])
        self.assertEqual(len(out[0]["title"]), 300)
        with self.assertRaises(AdapterError) as caught:
            self._drive([self._ara_row(claim="x" * 301)])
        self.assertEqual(caught.exception.reason, "ARAFCTS_TITLE_LIMIT_EXCEEDED")

    def test_acquisition_date_only_source_of_ingested_at(self):
        rows = [self._ara_row("C1", date="2021-03-01")]
        out = self._drive(rows, acquisition=ACQ)
        self.assertEqual(out[0]["ingestedAt"], "2026-12-30T00:00:00Z")
        with self.assertRaises(AdapterError) as caught:
            self._drive(rows, acquisition={"acquiredAt": None})
        self.assertEqual(
            caught.exception.reason, "SOURCE_ACQUISITION_METADATA_MISSING"
        )

    def test_payload_output_is_contract_valid(self):
        out = self._drive([self._ara_row()])
        self.assertEqual(validate_payload(out[0]), out[0])


@unittest.skipUnless(
    _real_pa is not None, "real pyarrow unavailable; install pyarrow==17.0.0 to run"
)
class RealParquetLoadTests(unittest.TestCase):
    """Genuine pyarrow round-trip for adapters._load_parquet_rows.

    Deliberately outside every fake sys.modules fixture above: when the
    real library is installed (CI de-pii-tests installs the pinned
    pyarrow==17.0.0) the tiny synthetic file is written and read back
    with the real pyarrow.parquet implementation. Without the library
    this class skips and must not be counted as coverage.
    """

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.rows = [
            {"ClaimID": "C1", "claim": "synthetic claim one", "claim_type": 0},
            {"ClaimID": "C2", "claim": "synthetic claim two", "claim_type": 1},
        ]
        self.file = self.base / "tiny.parquet"
        _real_pq.write_table(_real_pa.Table.from_pylist(self.rows), str(self.file))

    def test_real_parquet_exact_round_trip(self):
        self.assertEqual(ad._load_parquet_rows(self.file), self.rows)

    def test_corrupt_bytes_fail_closed(self):
        corrupt = self.base / "corrupt.parquet"
        corrupt.write_bytes(b"not a parquet file")
        with self.assertRaises(AdapterError) as caught:
            ad._load_parquet_rows(corrupt)
        self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_MISMATCH")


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
