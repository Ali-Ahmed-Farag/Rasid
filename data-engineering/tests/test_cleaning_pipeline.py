"""DE-T-030: enforceable cleaning pipeline, quality report, and lineage tests.

Fixtures are synthetic/reserved-safe only. They prove pipeline behavior and
never substitute for a real dataset.
"""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cleaning.pipeline import (  # noqa: E402
    CLEANING_PIPELINE_VERSION,
    CleaningPipelineError,
    CleaningResult,
    clean_records,
    validate_content_record,
)
from cleaning.receipt import CleaningResult as ReceiptCleaningResult  # noqa: E402
from cleaning.receipt import (  # noqa: E402
    PURPOSE_DESTINATIONS,
    DestinationKind,
    destination_kind_for_purpose,
    is_qdrant_purpose,
)
from pii.loader import load_patterns  # noqa: E402
from sources.registry import load_current_patterns_version  # noqa: E402
from test_qdrant_payload import valid_payload  # noqa: E402
from test_source_gate import complete_record  # noqa: E402

PATTERNS = load_patterns(Path(__file__).resolve().parents[1] / "contracts" / "pii" / "patterns.json")


def content_record(purpose="kb", source_type="FactCheck", **overrides):
    record = valid_payload(source_type)
    record["text"] = "اتصل على test@example.com أو ٠١٠١٢٣٤٥٦٧٨"
    record["purpose"] = purpose
    record.update(overrides)
    return record


class SourceGateTests(unittest.TestCase):
    def test_accepted_source_valid_records_cleaned(self):
        records = [content_record(), content_record(source_type="ThreatFeed")]
        result = clean_records(complete_record(), records, purpose="kb", pattern_set=PATTERNS)
        self.assertIsInstance(result, CleaningResult)
        self.assertEqual(len(result.payloads), 2)
        self.assertIn("[EMAIL]", result.payloads[0]["text"])
        self.assertIn("[PHONE]", result.payloads[0]["text"])
        self.assertEqual(result.quality_report["acceptedCount"], 2)
        self.assertEqual(result.quality_report["rejectedCount"], 0)
        for payload in result.payloads:
            self.assertNotIn("purpose", payload)

    def test_rejected_source_fails_closed_with_no_output(self):
        source = complete_record()
        source["license"]["allowsUse"] = False
        with self.assertRaises(CleaningPipelineError) as caught:
            clean_records(source, [content_record()], purpose="kb", pattern_set=PATTERNS)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_ELIGIBLE:REJECTED")

    def test_deferred_source_fails_closed_with_no_output(self):
        source = complete_record()
        source["provenance"]["documented"] = False
        with self.assertRaises(CleaningPipelineError) as caught:
            clean_records(source, [content_record()], purpose="kb", pattern_set=PATTERNS)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_ELIGIBLE:DEFERRED")

    def test_missing_source_metadata_and_invalid_shape_fail_closed(self):
        for source in (None, {}, {"sourceId": "x"}):
            with self.subTest(source=source):
                with self.assertRaises(CleaningPipelineError) as caught:
                    clean_records(source, [content_record()], purpose="kb", pattern_set=PATTERNS)
                self.assertEqual(caught.exception.reason, "SOURCE_SCHEMA_INVALID")

    def test_stored_status_is_never_trusted(self):
        lying = complete_record()
        lying["status"] = "ACCEPTED"
        lying["license"]["allowsUse"] = None
        with self.assertRaises(CleaningPipelineError) as caught:
            clean_records(lying, [content_record()], purpose="kb", pattern_set=PATTERNS)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_ELIGIBLE:DEFERRED")


class ContentValidationTests(unittest.TestCase):
    def test_invalid_content_shapes_and_labels_rejected(self):
        bad_cases = []
        missing = content_record()
        del missing["category"]
        bad_cases.append(missing)
        bad_cases.append(content_record(category="Unsure"))
        bad_cases.append(content_record(category=None))
        bad_cases.append(content_record(title="   "))
        bad_cases.append(content_record(extraField="x"))
        bad_cases.append(content_record(purpose="other_purpose"))
        for record in bad_cases:
            with self.subTest(record=str(record)[:80]):
                self.assertTrue(validate_content_record(record))

        result = clean_records(
            complete_record(), bad_cases, purpose="kb", pattern_set=PATTERNS
        )
        self.assertEqual(result.payloads, ())
        self.assertEqual(result.quality_report["rejectedCount"], len(bad_cases))

    def test_scrub_failure_rejects_record_not_batch(self):
        # Partial-redaction guard fixture from DE-T-050 review (known vector).
        record = content_record(text="token " + "a" * 128 + "@x.com" + "_SECRET9")
        self.assertTrue(validate_content_record(record) == ())
        result = clean_records(
            complete_record(), [record, content_record()], purpose="kb", pattern_set=PATTERNS
        )
        self.assertEqual(result.quality_report["acceptedCount"], 1)
        self.assertEqual(
            result.quality_report["rejectionReasons"].get("SCRUB_FAILED"), 1
        )

    def test_purpose_mismatch_and_mixed_purpose_rejected(self):
        records = [
            content_record(purpose="baseline"),
            content_record(purpose="kb"),
            content_record(purpose="test_open"),
        ]
        result = clean_records(complete_record(), records, purpose="kb", pattern_set=PATTERNS)
        self.assertEqual(len(result.payloads), 1)
        self.assertEqual(result.quality_report["rejectionReasons"].get("PURPOSE_MISMATCH"), 2)

        with self.assertRaises(CleaningPipelineError) as caught:
            clean_records(complete_record(), records, purpose="invented", pattern_set=PATTERNS)
        self.assertEqual(caught.exception.reason, "PURPOSE_INVALID")


class ReportLineagePrivacyTests(unittest.TestCase):
    def test_quality_report_and_lineage_are_complete_and_safe(self):
        records = [content_record(), content_record(category="Unsure")]
        result = clean_records(complete_record(), records, purpose="kb", pattern_set=PATTERNS)
        quality = result.quality_report
        self.assertEqual(quality["inputCount"], 2)
        self.assertEqual(quality["acceptedCount"], 1)
        self.assertEqual(quality["rejectedCount"], 1)
        self.assertEqual(quality["sourceDecision"], "ACCEPTED")
        self.assertEqual(quality["patternsVersion"], load_current_patterns_version())
        self.assertEqual(quality["cleaningPipelineVersion"], CLEANING_PIPELINE_VERSION)

        lineage = result.lineage
        self.assertEqual(lineage["sourceId"], "synthetic-fixture-001")
        self.assertEqual(lineage["sourceVersion"], "1.0.0")
        self.assertEqual(lineage["purpose"], "kb")
        rendered = str(quality) + str(lineage)
        self.assertNotIn("test@example.com", rendered)
        self.assertNotIn("اتصل", rendered)

    def test_deterministic_repeated_execution_and_input_immutability(self):
        records = [content_record(), content_record(source_type="ThreatFeed")]
        source = complete_record()
        source_before = copy.deepcopy(source)
        records_before = copy.deepcopy(records)
        first = clean_records(source, records, purpose="kb", pattern_set=PATTERNS)
        second = clean_records(source, records, purpose="kb", pattern_set=PATTERNS)
        self.assertEqual(first, second)
        self.assertEqual(source, source_before)
        self.assertEqual(records, records_before)

    def test_non_list_records_fail_closed(self):
        for bad in (None, "text", {"a": 1}):
            with self.subTest(bad=type(bad).__name__):
                with self.assertRaises(CleaningPipelineError) as caught:
                    clean_records(complete_record(), bad, purpose="kb", pattern_set=PATTERNS)
                self.assertEqual(caught.exception.reason, "RECORDS_NOT_LIST")


class CleaningReceiptTests(unittest.TestCase):
    def test_receipt_binds_purpose_source_and_versions(self):
        result = clean_records(
            complete_record(), [content_record()], purpose="kb", pattern_set=PATTERNS
        )
        self.assertIsInstance(result, ReceiptCleaningResult)
        self.assertIs(CleaningResult, ReceiptCleaningResult)
        self.assertEqual(result.purpose, "kb")
        self.assertEqual(result.source_id, "synthetic-fixture-001")
        self.assertEqual(result.source_version, "1.0.0")
        self.assertEqual(result.source_decision, "ACCEPTED")
        self.assertEqual(result.patterns_version, PATTERNS.version)
        self.assertEqual(result.cleaning_pipeline_version, CLEANING_PIPELINE_VERSION)
        for payload in result.payloads:
            self.assertNotIn("purpose", payload)

    def test_receipt_cannot_be_constructed_directly(self):
        with self.assertRaises(TypeError):
            CleaningResult(
                purpose="kb",
                source_id="synthetic-fixture-001",
                source_version="1.0.0",
                source_decision="ACCEPTED",
                patterns_version=PATTERNS.version,
                cleaning_pipeline_version=CLEANING_PIPELINE_VERSION,
                payloads=[],
                quality_report={},
                lineage={},
            )

    def test_receipt_is_immutable_and_defensively_copied(self):
        records = [content_record()]
        result = clean_records(
            complete_record(), records, purpose="kb", pattern_set=PATTERNS
        )
        # Mutating the caller's input after cleaning must not affect the receipt.
        records[0]["text"] = "اتصل على test@example.com FORGED"
        # Mutating a handed-out payload copy must not affect the receipt.
        handed_out = result.payloads
        handed_out[0]["text"] = "اتصل على test@example.com FORGED"
        handed_out[0]["category"] = "Normal"
        self.assertIn("[EMAIL]", result.payloads[0]["text"])
        self.assertNotIn("test@example.com", result.payloads[0]["text"])
        self.assertNotIn("FORGED", result.payloads[0]["text"])
        self.assertEqual(result.payloads[0]["category"], "Scam")
        with self.assertRaises(AttributeError):
            result.purpose = "baseline"  # type: ignore[misc]

    def test_receipt_repr_is_content_free_and_mapping_compat(self):
        result = clean_records(
            complete_record(), [content_record()], purpose="kb", pattern_set=PATTERNS
        )
        rendered = repr(result)
        self.assertNotIn("test@example.com", rendered)
        self.assertNotIn("[EMAIL]", rendered)
        self.assertNotIn("Synthetic", rendered)
        self.assertEqual(result["payloads"], list(result.payloads))
        self.assertEqual(result["qualityReport"], result.quality_report)
        self.assertEqual(result["lineage"], result.lineage)
        with self.assertRaises(KeyError):
            result["nope"]


class PurposeDestinationMappingTests(unittest.TestCase):
    """Phase 1B.3 closed purpose → destination-kind mapping."""

    def test_mapping_is_closed_and_exact(self):
        self.assertEqual(
            dict(PURPOSE_DESTINATIONS),
            {
                "kb": DestinationKind.QDRANT_KNOWLEDGE_BASE,
                "baseline": DestinationKind.OFFLINE_TRAINING_ARTIFACTS,
                "prompt_examples": DestinationKind.PROMPT_ARTIFACTS,
                "test_open": DestinationKind.ISOLATED_READONLY_OPEN_EVALUATION,
                "test_egy": DestinationKind.ISOLATED_READONLY_EGYPTIAN_EVALUATION,
            },
        )
        with self.assertRaises(TypeError):
            PURPOSE_DESTINATIONS["kb"] = DestinationKind.PROMPT_ARTIFACTS  # type: ignore[index]

    def test_only_kb_is_qdrant_eligible(self):
        self.assertTrue(is_qdrant_purpose("kb"))
        for purpose in ("baseline", "prompt_examples", "test_open", "test_egy"):
            self.assertFalse(is_qdrant_purpose(purpose), purpose)
            self.assertIsNot(
                destination_kind_for_purpose(purpose),
                DestinationKind.QDRANT_KNOWLEDGE_BASE,
            )

    def test_missing_or_unknown_purpose_fails_closed(self):
        for bad in ("invented", "", None, 42, b"kb"):
            with self.subTest(purpose=bad):
                with self.assertRaises(ValueError):
                    destination_kind_for_purpose(bad)
                self.assertFalse(is_qdrant_purpose(bad))

    def test_non_qdrant_receipts_stay_bound_to_their_purpose(self):
        for purpose in ("baseline", "prompt_examples", "test_open", "test_egy"):
            with self.subTest(purpose=purpose):
                result = clean_records(
                    complete_record(),
                    [content_record(purpose=purpose)],
                    purpose=purpose,
                    pattern_set=PATTERNS,
                )
                self.assertEqual(result.purpose, purpose)
                self.assertEqual(len(result.payloads), 1)
                self.assertNotIn("purpose", result.payloads[0])
                # No relabeling path: a receipt for one purpose cannot be
                # turned into another purpose; reprocessing (a fresh
                # clean_records run for the new purpose) is required.
                for attr in ("with_purpose", "relabel", "rebind", "as_purpose"):
                    self.assertFalse(hasattr(result, attr), attr)
                with self.assertRaises(AttributeError):
                    result.purpose = "kb"  # type: ignore[misc]
                self.assertEqual(result.purpose, purpose)


if __name__ == "__main__":
    unittest.main()
