"""DE-T-030 (1C.4 Subtask 3): baseline record contract and path tests.

Synthetic fixtures only. Proves the typed baseline path reuses the
authoritative gate/patterns/scrub guarantees while preserving AFND
source semantics (labels, inheritance scope, publishedAt, anonymized
source ids) and never intersecting the Qdrant payload contract.
"""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cleaning.baseline import (  # noqa: E402
    BASELINE_FIELDS,
    BASELINE_LABELS,
    BASELINE_LABEL_SCOPE,
    BaselineCleaningError,
    BaselineResult,
    clean_baseline_records,
    validate_baseline_record,
)
from cleaning.pipeline import CleaningPipelineError  # noqa: E402
from pii.loader import load_patterns  # noqa: E402
from qdrant.ingestion import (  # noqa: E402
    REASON_INVALID_CLEANING_RESULT,
    IngestionGuardError,
    claims_current_binding,
    prepare_point,
)
from qdrant.payload import PayloadValidationError, validate_payload  # noqa: E402
from test_source_gate import complete_record  # noqa: E402

PATTERNS = load_patterns(
    Path(__file__).resolve().parents[1] / "contracts" / "pii" / "patterns.json"
)


def baseline_record(label="credible", **overrides):
    record = {
        "title": "Synthetic baseline title",
        "text": "Synthetic baseline body fixture.",
        "publishedAt": "2021-03-01T10:00:00",
        "sourceId": "source_7",
        "label": label,
        "labelScope": BASELINE_LABEL_SCOPE,
    }
    record.update(overrides)
    return record


class BaselineContractTests(unittest.TestCase):
    def test_all_three_labels_valid_and_distinct_from_payload_categories(self):
        self.assertEqual(
            set(BASELINE_LABELS) & {"Scam", "Misinformation", "Normal"}, set()
        )
        for label in ("credible", "not credible", "undecided"):
            self.assertEqual(validate_baseline_record(baseline_record(label)), ())

    def test_unknown_label_or_scope_rejected(self):
        self.assertIn("BASELINE_LABEL_INVALID", validate_baseline_record(baseline_record(label="Misinformation")))
        self.assertIn(
            "BASELINE_LABEL_SCOPE_INVALID",
            validate_baseline_record(baseline_record(labelScope="article_verified")),
        )

    def test_shape_is_exact_and_has_no_payload_fields(self):
        self.assertEqual(
            set(BASELINE_FIELDS),
            {"title", "text", "publishedAt", "sourceId", "label", "labelScope"},
        )
        self.assertNotIn("url", BASELINE_FIELDS)
        self.assertNotIn("ingestedAt", BASELINE_FIELDS)
        self.assertNotIn("category", BASELINE_FIELDS)
        missing = {f: v for f, v in baseline_record().items() if f != "label"}
        self.assertIn("BASELINE_SHAPE_INVALID", validate_baseline_record(missing))

    def test_published_at_must_parse_and_is_never_ingested_at(self):
        self.assertIn(
            "BASELINE_PUBLISHEDAT_INVALID",
            validate_baseline_record(baseline_record(publishedAt="not-a-date")),
        )
        self.assertEqual(validate_baseline_record(baseline_record(publishedAt="2021-03-01")), ())

    def test_baseline_record_is_not_a_qdrant_payload(self):
        record = baseline_record()
        with self.assertRaises(PayloadValidationError):
            validate_payload(record)
        with self.assertRaises(IngestionGuardError) as caught:
            prepare_point(record, binding=claims_current_binding(), source_id="synthetic-source", record_id="r1")
        self.assertEqual(caught.exception.reason, REASON_INVALID_CLEANING_RESULT)


class BaselineCleaningPathTests(unittest.TestCase):
    def _clean(self, records, purpose="baseline", source=None, pattern_set=PATTERNS):
        return clean_baseline_records(
            source if source is not None else complete_record(),
            records,
            purpose=purpose,
            pattern_set=pattern_set,
        )

    def test_labels_survive_cleaning_untouched(self):
        result = self._clean([
            baseline_record("credible"),
            baseline_record("not credible"),
            baseline_record("undecided"),
        ])
        self.assertEqual([r["label"] for r in result.records], ["credible", "not credible", "undecided"])
        self.assertEqual(result.quality_report["labelCounts"], {"credible": 1, "not credible": 1, "undecided": 1})
        for r in result.records:
            self.assertEqual(r["labelScope"], BASELINE_LABEL_SCOPE)
            self.assertEqual(r["publishedAt"], "2021-03-01T10:00:00")
            self.assertEqual(r["sourceId"], "source_7")

    def test_pii_scrubbed_from_title_and_text_same_engine(self):
        result = self._clean([
            baseline_record(
                title="Contact test@example.com now",
                text="اتصل على test@example.com أو ٠١٠١٢٣٤٥٦٧٨",
            )
        ])
        rec = result.records[0]
        self.assertIn("[EMAIL]", rec["title"])
        self.assertIn("[EMAIL]", rec["text"])
        self.assertIn("[PHONE]", rec["text"])
        self.assertNotIn("test@example.com", str(result.records))

    def test_invalid_and_guard_records_rejected_not_silently_dropped(self):
        guard_vector = "token " + "a" * 128 + "@x.com" + "_SECRET9"
        result = self._clean([
            baseline_record(),
            baseline_record(title="   "),
            baseline_record(text=guard_vector),
            baseline_record(label="bogus"),
        ])
        self.assertEqual(len(result.records), 1)
        reasons = result.quality_report["rejectionReasons"]
        self.assertEqual(reasons.get("BASELINE_TITLE_INVALID"), 1)
        self.assertEqual(reasons.get("SCRUB_FAILED"), 1)
        self.assertEqual(reasons.get("BASELINE_LABEL_INVALID"), 1)
        self.assertNotIn("SENTINEL", str(reasons))
        self.assertNotIn("_SECRET9", str(result.quality_report))

    def test_wrong_purpose_fails_closed(self):
        for bad in ("kb", "test_open", "invented", None):
            with self.subTest(purpose=bad):
                with self.assertRaises(BaselineCleaningError) as caught:
                    self._clean([baseline_record()], purpose=bad)
                self.assertEqual(caught.exception.reason, "BASELINE_PURPOSE_REQUIRED")

    def test_source_gate_enforced(self):
        rejected = complete_record()
        rejected["license"]["allowsUse"] = False
        with self.assertRaises(BaselineCleaningError) as caught:
            self._clean([baseline_record()], source=rejected)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_ELIGIBLE:REJECTED")
        deferred = complete_record()
        deferred["provenance"]["documented"] = False
        with self.assertRaises(BaselineCleaningError) as caught:
            self._clean([baseline_record()], source=deferred)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_ELIGIBLE:DEFERRED")

    def test_explicit_scrub_failed_is_never_upgraded(self):
        source = complete_record()
        source["scrubStatus"] = {"result": "failed", "patternsVersion": PATTERNS.version}
        original = copy.deepcopy(source)
        with self.assertRaises(BaselineCleaningError) as caught:
            self._clean([baseline_record()], source=source)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_ELIGIBLE:REJECTED")
        self.assertEqual(source, original)  # caller record unmutated; no receipt issued

    def test_not_run_scrub_status_is_deferred_not_upgraded(self):
        source = complete_record()
        source["scrubStatus"] = {"result": "not_run", "patternsVersion": None}
        original = copy.deepcopy(source)
        with self.assertRaises(BaselineCleaningError) as caught:
            self._clean([baseline_record()], source=source)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_ELIGIBLE:DEFERRED")
        self.assertEqual(source, original)

    def test_passed_missing_or_stale_version_re_scrubbed_at_current(self):
        for version in (None, "0.0.0-fixture"):
            with self.subTest(patternsVersion=version):
                source = complete_record()
                source["scrubStatus"] = {"result": "passed", "patternsVersion": version}
                original = copy.deepcopy(source)
                result = self._clean([baseline_record()], source=source)
                self.assertEqual(result.source_decision, "ACCEPTED")
                self.assertEqual(result.patterns_version, PATTERNS.version)
                self.assertEqual(len(result.records), 1)
                self.assertEqual(source, original)  # historical record untouched

    def test_stale_passed_without_successful_scrub_is_not_accepted(self):
        guard_vector = "token " + "a" * 128 + "@x.com" + "_SECRET9"
        cases = (
            ("empty", []),
            ("rejected-before-scrub", [baseline_record(title="   ")]),
            ("scrub-failure-only", [baseline_record(text=guard_vector)]),
        )
        for version in (None, "0.0.0-fixture"):
            for label, records in cases:
                with self.subTest(patternsVersion=version, case=label):
                    source = complete_record()
                    source["scrubStatus"] = {
                        "result": "passed",
                        "patternsVersion": version,
                    }
                    original = copy.deepcopy(source)
                    with self.assertRaises(BaselineCleaningError) as caught:
                        self._clean(records, source=source)
                    self.assertEqual(
                        caught.exception.reason, "SOURCE_NOT_ELIGIBLE:DEFERRED"
                    )
                    self.assertEqual(source, original)

    def test_stale_passed_plus_other_deferral_stops_before_any_scrub(self):
        from unittest import mock

        for version in (None, "0.0.0-fixture"):
            with self.subTest(patternsVersion=version):
                source = complete_record()
                source["scrubStatus"] = {
                    "result": "passed",
                    "patternsVersion": version,
                }
                source["provenance"]["documented"] = False
                original = copy.deepcopy(source)
                with mock.patch("cleaning.baseline.scrub") as scrub_mock:
                    with self.assertRaises(BaselineCleaningError) as caught:
                        self._clean([baseline_record()], source=source)
                self.assertEqual(
                    caught.exception.reason, "SOURCE_NOT_ELIGIBLE:DEFERRED"
                )
                scrub_mock.assert_not_called()
                self.assertEqual(source, original)

    def test_pattern_content_integrity_shared_with_payload_path(self):
        from dataclasses import replace

        stale = replace(PATTERNS, version="0.0.0-stale")
        with self.assertRaises(BaselineCleaningError) as caught:
            self._clean([baseline_record()], pattern_set=stale)
        self.assertEqual(caught.exception.reason, "PATTERNS_VERSION_MISMATCH")
        weakened = replace(PATTERNS, patterns=())
        with self.assertRaises(BaselineCleaningError) as caught:
            self._clean([baseline_record()], pattern_set=weakened)
        self.assertEqual(caught.exception.reason, "PATTERNS_CONTENT_MISMATCH")

    def test_result_is_immutable_defensively_copied_and_content_free(self):
        records = [baseline_record()]
        result = self._clean(records)
        records[0]["title"] = "MUTATED AFTER"
        handed = result.records
        handed[0]["label"] = "undecided"  # attempt relabel via handed-out copy
        self.assertEqual(result.records[0]["label"], "credible")
        self.assertEqual(result.records[0]["title"], "Synthetic baseline title")
        with self.assertRaises(AttributeError):
            result.purpose = "kb"  # type: ignore[misc]
        self.assertNotIn("MUTATED", repr(result))

    def test_direct_construction_guarded(self):
        with self.assertRaises(TypeError):
            BaselineResult(
                purpose="baseline",
                source_id="x",
                source_version="1",
                source_decision="ACCEPTED",
                patterns_version=PATTERNS.version,
                cleaning_pipeline_version="de-cleaning-pipeline-v1",
                records=[],
                quality_report={},
                lineage={},
            )

    def test_deterministic_repeat(self):
        first = self._clean([baseline_record("undecided")])
        second = self._clean([baseline_record("undecided")])
        self.assertEqual(first.records, second.records)
        self.assertEqual(first.quality_report, second.quality_report)
        self.assertEqual(first.lineage, second.lineage)

    def test_lineage_binds_source_and_purpose(self):
        result = self._clean([baseline_record()])
        self.assertEqual(result.lineage["purpose"], "baseline")
        self.assertEqual(result.lineage["sourceId"], "synthetic-fixture-001")
        self.assertEqual(result.purpose, "baseline")
        self.assertEqual(result.source_decision, "ACCEPTED")
        self.assertEqual(result.patterns_version, PATTERNS.version)

    def test_records_not_list_fails_closed(self):
        for bad in (None, "text", {"a": 1}):
            with self.subTest(bad=type(bad).__name__):
                with self.assertRaises(BaselineCleaningError) as caught:
                    self._clean(bad)
                self.assertEqual(caught.exception.reason, "RECORDS_NOT_LIST")


if __name__ == "__main__":
    unittest.main()
