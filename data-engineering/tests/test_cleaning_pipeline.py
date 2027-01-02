"""DE-T-030: enforceable cleaning pipeline, quality report, and lineage tests.

Fixtures are synthetic/reserved-safe only. They prove pipeline behavior and
never substitute for a real dataset.
"""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from unittest import mock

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
from pii.loader import ContractError, load_patterns  # noqa: E402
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

    def test_explicit_scrub_failed_is_never_upgraded(self):
        source = complete_record()
        source["scrubStatus"] = {"result": "failed", "patternsVersion": PATTERNS.version}
        original = copy.deepcopy(source)
        with self.assertRaises(CleaningPipelineError) as caught:
            clean_records(source, [content_record()], purpose="kb", pattern_set=PATTERNS)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_ELIGIBLE:REJECTED")
        self.assertEqual(source, original)  # caller record unmutated; no receipt issued

    def test_not_run_scrub_status_is_deferred_not_upgraded(self):
        source = complete_record()
        source["scrubStatus"] = {"result": "not_run", "patternsVersion": None}
        original = copy.deepcopy(source)
        with self.assertRaises(CleaningPipelineError) as caught:
            clean_records(source, [content_record()], purpose="kb", pattern_set=PATTERNS)
        self.assertEqual(caught.exception.reason, "SOURCE_NOT_ELIGIBLE:DEFERRED")
        self.assertEqual(source, original)

    def test_passed_missing_or_stale_version_re_scrubbed_at_current(self):
        for version in (None, "0.0.0-fixture"):
            with self.subTest(patternsVersion=version):
                source = complete_record()
                source["scrubStatus"] = {"result": "passed", "patternsVersion": version}
                original = copy.deepcopy(source)
                result = clean_records(
                    source, [content_record()], purpose="kb", pattern_set=PATTERNS
                )
                self.assertEqual(result.source_decision, "ACCEPTED")
                self.assertEqual(result.patterns_version, PATTERNS.version)
                self.assertIn("[EMAIL]", result.payloads[0]["text"])
                self.assertEqual(source, original)  # historical record untouched

    def test_stale_passed_without_successful_scrub_is_not_accepted(self):
        guard_vector = "token " + "a" * 128 + "@x.com" + "_SECRET9"
        cases = (
            ("empty", []),
            ("rejected-before-scrub", [content_record(title="   ")]),
            ("scrub-failure-only", [content_record(text=guard_vector)]),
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
                    with self.assertRaises(CleaningPipelineError) as caught:
                        clean_records(
                            source, records, purpose="kb", pattern_set=PATTERNS
                        )
                    self.assertEqual(
                        caught.exception.reason, "SOURCE_NOT_ELIGIBLE:DEFERRED"
                    )
                    self.assertEqual(source, original)

    def test_stale_passed_plus_other_deferral_stops_before_any_scrub(self):
        for version in (None, "0.0.0-fixture"):
            with self.subTest(patternsVersion=version):
                source = complete_record()
                source["scrubStatus"] = {
                    "result": "passed",
                    "patternsVersion": version,
                }
                source["provenance"]["documented"] = False
                original = copy.deepcopy(source)
                with mock.patch(
                    "cleaning.pipeline.scrub"
                ) as scrub_mock:
                    with self.assertRaises(CleaningPipelineError) as caught:
                        clean_records(
                            source,
                            [content_record()],
                            purpose="kb",
                            pattern_set=PATTERNS,
                        )
                self.assertEqual(
                    caught.exception.reason, "SOURCE_NOT_ELIGIBLE:DEFERRED"
                )
                scrub_mock.assert_not_called()
                self.assertEqual(source, original)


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


class PatternVersionEnforcementTests(unittest.TestCase):
    """Phase 1B.5 Fix 1: stale/unsupported patterns never mint receipts."""

    def test_stale_patterns_rejected_for_all_purposes(self):
        from dataclasses import replace

        stale = replace(PATTERNS, version="0.0.0-stale")
        for purpose in ("kb", "baseline", "prompt_examples", "test_open", "test_egy"):
            with self.subTest(purpose=purpose):
                with self.assertRaises(CleaningPipelineError) as caught:
                    clean_records(
                        complete_record(),
                        [content_record(purpose=purpose)],
                        purpose=purpose,
                        pattern_set=stale,
                    )
                self.assertEqual(caught.exception.reason, "PATTERNS_VERSION_MISMATCH")

    def test_garbage_pattern_set_version_rejected_deterministically(self):
        class FakePatterns:
            version = "not-a-version"

        with self.assertRaises(CleaningPipelineError) as caught:
            clean_records(
                complete_record(), [content_record()], purpose="kb",
                pattern_set=FakePatterns(),  # type: ignore[arg-type]
            )
        self.assertEqual(caught.exception.reason, "PATTERNS_VERSION_MISMATCH")

    def test_current_patterns_version_still_mints_receipt(self):
        result = clean_records(
            complete_record(), [content_record()], purpose="kb", pattern_set=PATTERNS
        )
        self.assertEqual(result.patterns_version, PATTERNS.version)
        self.assertEqual(len(result.payloads), 1)


class PatternContentIntegrityTests(unittest.TestCase):
    """Phase 1B.5.1: same-version altered content never mints a receipt."""

    def assert_content_rejected(self, pattern_set, purpose="kb"):
        with self.assertRaises(CleaningPipelineError) as caught:
            clean_records(
                complete_record(),
                [content_record(purpose=purpose)],
                purpose=purpose,
                pattern_set=pattern_set,
            )
        self.assertEqual(caught.exception.reason, "PATTERNS_CONTENT_MISMATCH")

    def test_same_version_empty_patterns_rejected(self):
        from dataclasses import replace

        self.assert_content_rejected(replace(PATTERNS, patterns=()))

    def test_same_version_weakened_regex_rejected(self):
        from dataclasses import replace

        weakened = (replace(PATTERNS.patterns[0], regex="ZZZnever"),) + PATTERNS.patterns[1:]
        self.assert_content_rejected(replace(PATTERNS, patterns=weakened))

    def test_same_version_modified_replacement_rejected(self):
        from dataclasses import replace

        original = PATTERNS.patterns[0].replacement
        altered = "[PHONE]" if original != "[PHONE]" else "[EMAIL]"
        modified = (replace(PATTERNS.patterns[0], replacement=altered),) + PATTERNS.patterns[1:]
        self.assert_content_rejected(replace(PATTERNS, patterns=modified))

    def test_same_version_missing_pattern_rejected(self):
        from dataclasses import replace

        self.assert_content_rejected(replace(PATTERNS, patterns=PATTERNS.patterns[1:]))

    def test_same_version_additional_pattern_rejected(self):
        from dataclasses import replace

        extra = replace(PATTERNS.patterns[0], id="extra_pattern")
        self.assert_content_rejected(
            replace(PATTERNS, patterns=PATTERNS.patterns + (extra,))
        )

    def test_same_version_reordered_patterns_rejected(self):
        from dataclasses import replace

        # Order is semantically relevant (BD-90 pattern-file order).
        self.assert_content_rejected(
            replace(PATTERNS, patterns=tuple(reversed(PATTERNS.patterns)))
        )

    def test_altered_content_rejected_for_all_purposes(self):
        from dataclasses import replace

        altered = replace(PATTERNS, patterns=())
        for purpose in ("kb", "baseline", "prompt_examples", "test_open", "test_egy"):
            with self.subTest(purpose=purpose):
                self.assert_content_rejected(altered, purpose=purpose)

    def test_exact_authoritative_content_accepted(self):
        # A fresh load of the contract file: different compiled objects,
        # identical (id, regex, replacement) triples in order.
        fresh = load_patterns(
            Path(__file__).resolve().parents[1] / "contracts" / "pii" / "patterns.json"
        )
        result = clean_records(
            complete_record(), [content_record()], purpose="kb", pattern_set=fresh
        )
        self.assertEqual(len(result.payloads), 1)
        self.assertIn("[EMAIL]", result.payloads[0]["text"])

    def test_scrub_uses_verified_authoritative_patterns_not_supplied_compiled(self):
        # Triples identical but compiled regexes poisoned: acceptance plus
        # correct redaction proves the authoritative set is the runtime set.
        import re as _re
        from dataclasses import replace

        poisoned = tuple(
            replace(p, compiled=_re.compile("ZZZnever")) for p in PATTERNS.patterns
        )
        result = clean_records(
            complete_record(),
            [content_record()],
            purpose="kb",
            pattern_set=replace(PATTERNS, patterns=poisoned),
        )
        self.assertEqual(len(result.payloads), 1)
        self.assertIn("[EMAIL]", result.payloads[0]["text"])
        self.assertIn("[PHONE]", result.payloads[0]["text"])


class PatternContractRegressionTests(unittest.TestCase):
    """Phase 1B.5.3: authoritative load count and contract-failure paths."""

    def test_exactly_one_authoritative_load_when_pattern_set_supplied(self):
        with mock.patch(
            "cleaning.pipeline.load_patterns", side_effect=load_patterns
        ) as mocked_load:
            result = clean_records(
                complete_record(), [content_record()], purpose="kb",
                pattern_set=PATTERNS,
            )
        mocked_load.assert_called_once()
        self.assertEqual(len(result.payloads), 1)

    def test_exactly_one_authoritative_load_when_pattern_set_omitted(self):
        with mock.patch(
            "cleaning.pipeline.load_patterns", side_effect=load_patterns
        ) as mocked_load:
            result = clean_records(
                complete_record(), [content_record()], purpose="kb"
            )
        mocked_load.assert_called_once()
        self.assertEqual(len(result.payloads), 1)

    def test_contract_failure_all_purposes_no_gate_evaluation_no_receipt(self):
        with mock.patch(
            "cleaning.pipeline.load_patterns",
            side_effect=ContractError("simulated contract failure"),
        ), mock.patch("cleaning.pipeline.evaluate") as gate_mock:
            for purpose in ("kb", "baseline", "prompt_examples", "test_open", "test_egy"):
                with self.subTest(purpose=purpose):
                    # Raises before any CleaningResult can be produced.
                    with self.assertRaises(CleaningPipelineError) as caught:
                        clean_records(
                            complete_record(),
                            [content_record(purpose=purpose)],
                            purpose=purpose,
                            pattern_set=PATTERNS,
                        )
                    self.assertEqual(
                        caught.exception.reason, "PATTERNS_CONTRACT_UNAVAILABLE"
                    )
            gate_mock.assert_not_called()


class MetadataPiiTests(unittest.TestCase):
    """Phase 1B.5 Fix 2: PII-shaped metadata rejects; never modified."""

    def _clean_one(self, record):
        return clean_records(
            complete_record(), [record], purpose="kb", pattern_set=PATTERNS
        )

    def test_pii_in_url_rejected_without_exposing_value(self):
        result = self._clean_one(
            content_record(url="https://example.org/fact-check?contact=test@example.com")
        )
        self.assertEqual(result.payloads, ())
        self.assertEqual(
            result.quality_report["rejectionReasons"].get("METADATA_PII:url"), 1
        )
        rendered = str(result.quality_report) + str(result.lineage)
        self.assertNotIn("test@example.com", rendered)

    def test_pii_in_source_name_rejected_without_exposing_value(self):
        result = self._clean_one(content_record(sourceName="test@example.com Bureau"))
        self.assertEqual(result.payloads, ())
        self.assertEqual(
            result.quality_report["rejectionReasons"].get("METADATA_PII:sourceName"), 1
        )
        self.assertNotIn("test@example.com", str(result.quality_report))

    def test_pii_in_license_rejected_without_exposing_value(self):
        result = self._clean_one(content_record(license="Licence test@example.com"))
        self.assertEqual(result.payloads, ())
        self.assertEqual(
            result.quality_report["rejectionReasons"].get("METADATA_PII:license"), 1
        )
        self.assertNotIn("test@example.com", str(result.quality_report))

    def test_metadata_guard_vector_rejected(self):
        source_name = "token " + "a" * 128 + "@x.com" + "_SECRET9"
        result = self._clean_one(content_record(sourceName=source_name))
        self.assertEqual(result.payloads, ())
        self.assertEqual(
            result.quality_report["rejectionReasons"].get("METADATA_PII:sourceName"), 1
        )
        self.assertNotIn("_SECRET9", str(result.quality_report))

    def test_clean_metadata_succeeds_and_is_preserved_verbatim(self):
        record = content_record()  # PII only in text; metadata is clean
        result = self._clean_one(record)
        self.assertEqual(len(result.payloads), 1)
        payload = result.payloads[0]
        self.assertEqual(payload["url"], record["url"])
        self.assertEqual(payload["sourceName"], record["sourceName"])
        self.assertEqual(payload["license"], record["license"])
        self.assertIn("[EMAIL]", payload["text"])
        self.assertNotIn("test@example.com", payload["text"])


class ReceiptTrustBoundaryTests(unittest.TestCase):
    """Phase 1B.5 Fix 3: supported-API protection, documented limits."""

    def test_producer_token_is_importable_documented_limitation(self):
        # Documented trust boundary (receipt.py): the token guards the
        # supported public API against accidental construction; it is NOT
        # cryptographic authenticity and private module names are not
        # inaccessible to import-capable same-process callers. This test
        # pins that documented limitation so any future hardening must
        # deliberately update it.
        from cleaning.receipt import _PRODUCER_TOKEN

        payload = content_record()
        payload["text"] = "Synthetic payload text fixture."
        del payload["purpose"]
        forged = CleaningResult(
            purpose="kb",
            source_id="synthetic-fixture-001",
            source_version="1.0.0",
            source_decision="ACCEPTED",
            patterns_version=PATTERNS.version,
            cleaning_pipeline_version=CLEANING_PIPELINE_VERSION,
            payloads=[payload],
            quality_report={},
            lineage={},
            _producer_token=_PRODUCER_TOKEN,
        )
        self.assertEqual(forged.purpose, "kb")


if __name__ == "__main__":
    unittest.main()
