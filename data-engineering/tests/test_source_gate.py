"""DE-T-020 slice 1: pure acceptance-gate behaviour (fail-closed).

All fixtures are small synthetic records. No real source is accepted,
and no candidate status changes: every record here is invented test data.
"""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sources.gate import (  # noqa: E402
    ATTRIBUTION_EVIDENCE_MISSING,
    ATTRIBUTION_NOT_SATISFIED,
    Decision,
    LANGUAGE_NOT_ARABIC,
    LICENSE_EVIDENCE_MISSING,
    LICENSE_PROHIBITS_USE,
    ORIGIN_LLM_GENERATED,
    ORIGIN_MACHINE_TRANSLATED,
    PROVENANCE_NOT_DOCUMENTED,
    QUALITY_NOT_ASSESSED,
    QUALITY_UNSUITABLE,
    SCHEMA_INVALID,
    SCRUB_FAILED,
    SCRUB_NOT_RUN,
    SCRUB_VERSION_MISMATCH,
    SCRUB_VERSION_MISSING,
    evaluate,
)
from sources.registry import load_current_patterns_version  # noqa: E402

CURRENT_VERSION = load_current_patterns_version()


def complete_record() -> dict:
    return {
        "sourceId": "synthetic-fixture-001",
        "sourceName": "Synthetic Fixture Source",
        "sourceUrl": "https://example.invalid/source",
        "license": {
            "name": "Fixture Licence",
            "allowsUse": True,
            "evidenceRef": "fixture:licence-text",
        },
        "attribution": {
            "required": True,
            "satisfied": True,
            "evidenceRef": "fixture:attribution",
        },
        "version": "1.0.0",
        "provenance": {
            "documented": True,
            "origin": "human_arabic_original",
            "evidenceRef": "fixture:provenance",
        },
        "language": "ar",
        "quality": {
            "assessed": True,
            "suitable": True,
            "evidenceRef": "fixture:quality",
        },
        "collectionDate": "2026-12-23",
        "status": "PENDING_VERIFICATION",
        "approvalEvidence": "fixture:approval",
        "scrubStatus": {"result": "passed", "patternsVersion": CURRENT_VERSION},
    }


def mutated(mutate) -> dict:
    rec = copy.deepcopy(complete_record())
    mutate(rec)
    return rec


class AcceptedTests(unittest.TestCase):
    def test_complete_record_is_accepted_and_build_eligible(self) -> None:
        result = evaluate(complete_record(), CURRENT_VERSION)
        self.assertEqual(result.decision, Decision.ACCEPTED)
        self.assertEqual(result.reasons, ())
        self.assertTrue(result.build_eligible)

    def test_attribution_not_required_is_accepted_when_rest_complete(self) -> None:
        rec = mutated(lambda r: r["attribution"].update(required=False, satisfied=None, evidenceRef=None))
        result = evaluate(rec, CURRENT_VERSION)
        self.assertEqual(result.decision, Decision.ACCEPTED)
        self.assertTrue(result.build_eligible)


class DeferredTests(unittest.TestCase):
    def assert_deferred(self, record: dict, *codes: str) -> None:
        result = evaluate(record, CURRENT_VERSION)
        self.assertEqual(result.decision, Decision.DEFERRED)
        self.assertFalse(result.build_eligible)
        for code in codes:
            self.assertIn(code, result.reasons)

    def test_missing_licence_evidence(self) -> None:
        self.assert_deferred(
            mutated(lambda r: r["license"].update(allowsUse=None)),
            LICENSE_EVIDENCE_MISSING,
        )
        self.assert_deferred(
            mutated(lambda r: r["license"].update(evidenceRef=None)),
            LICENSE_EVIDENCE_MISSING,
        )

    def test_missing_attribution(self) -> None:
        self.assert_deferred(
            mutated(lambda r: r["attribution"].update(satisfied=None)),
            ATTRIBUTION_EVIDENCE_MISSING,
        )
        self.assert_deferred(
            mutated(lambda r: r["attribution"].update(required=None)),
            ATTRIBUTION_EVIDENCE_MISSING,
        )

    def test_missing_provenance(self) -> None:
        self.assert_deferred(
            mutated(lambda r: r["provenance"].update(documented=False)),
            PROVENANCE_NOT_DOCUMENTED,
        )

    def test_scrub_not_run(self) -> None:
        self.assert_deferred(
            mutated(lambda r: r["scrubStatus"].update(result="not_run", patternsVersion=None)),
            SCRUB_NOT_RUN,
        )

    def test_scrub_version_missing_or_mismatched(self) -> None:
        self.assert_deferred(
            mutated(lambda r: r["scrubStatus"].update(patternsVersion=None)),
            SCRUB_VERSION_MISSING,
        )
        self.assert_deferred(
            mutated(lambda r: r["scrubStatus"].update(patternsVersion="0.0.0-fixture")),
            SCRUB_VERSION_MISMATCH,
        )

    def test_quality_not_assessed(self) -> None:
        self.assert_deferred(
            mutated(lambda r: r["quality"].update(assessed=False, suitable=None)),
            QUALITY_NOT_ASSESSED,
        )

    def test_schema_invalid_record_is_deferred_fail_closed(self) -> None:
        rec = complete_record()
        del rec["sourceId"]
        result = evaluate(rec, CURRENT_VERSION)
        self.assertEqual(result.decision, Decision.DEFERRED)
        self.assertIn(SCHEMA_INVALID, result.reasons)
        self.assertFalse(result.build_eligible)
        self.assertTrue(result.schema_errors)

    def test_unhashable_enum_values_fail_closed_without_exception(self) -> None:
        # Regression: malformed enum types must defer, never crash or accept.
        variants = []
        for bad in ([], {}):
            variants.append(mutated(lambda r, b=bad: r.update(status=b)))
            variants.append(mutated(lambda r, b=bad: r["provenance"].update(origin=b)))
            variants.append(mutated(lambda r, b=bad: r["scrubStatus"].update(result=b)))
        for rec in variants:
            result = evaluate(rec, CURRENT_VERSION)  # must not raise
            self.assertEqual(result.decision, Decision.DEFERRED)
            self.assertFalse(result.build_eligible)
            self.assertIn(SCHEMA_INVALID, result.reasons)

    def test_non_string_keys_fail_closed_without_exception(self) -> None:
        # Regression: non-string keys must defer, never crash or accept.
        variants = []
        rec = complete_record(); rec[1] = "x"; variants.append(rec)
        rec = complete_record(); rec["license"][2] = "x"; variants.append(rec)
        rec = complete_record(); rec["unknownField"] = "x"; rec[3] = "y"; variants.append(rec)
        rec = complete_record(); rec["collectionDate"] = "2026-W52-4"; variants.append(rec)
        for rec in variants:
            result = evaluate(rec, CURRENT_VERSION)  # must not raise
            self.assertEqual(result.decision, Decision.DEFERRED)
            self.assertFalse(result.build_eligible)
            self.assertIn(SCHEMA_INVALID, result.reasons)

    def test_stored_accepted_status_is_never_trusted(self) -> None:
        # A record claiming ACCEPTED with incomplete evidence stays deferred.
        rec = mutated(lambda r: r["license"].update(allowsUse=None))
        rec["status"] = "ACCEPTED"
        self.assert_deferred(rec, LICENSE_EVIDENCE_MISSING)


class RejectedTests(unittest.TestCase):
    def assert_rejected(self, record: dict, *codes: str) -> None:
        result = evaluate(record, CURRENT_VERSION)
        self.assertEqual(result.decision, Decision.REJECTED)
        self.assertFalse(result.build_eligible)
        for code in codes:
            self.assertIn(code, result.reasons)

    def test_licence_prohibits_use(self) -> None:
        self.assert_rejected(
            mutated(lambda r: r["license"].update(allowsUse=False)),
            LICENSE_PROHIBITS_USE,
        )

    def test_required_attribution_not_satisfied(self) -> None:
        self.assert_rejected(
            mutated(lambda r: r["attribution"].update(satisfied=False)),
            ATTRIBUTION_NOT_SATISFIED,
        )

    def test_scrub_failed(self) -> None:
        self.assert_rejected(
            mutated(lambda r: r["scrubStatus"].update(result="failed")),
            SCRUB_FAILED,
        )

    def test_machine_translated_content(self) -> None:
        self.assert_rejected(
            mutated(lambda r: r["provenance"].update(origin="machine_translated")),
            ORIGIN_MACHINE_TRANSLATED,
        )

    def test_llm_generated_content(self) -> None:
        self.assert_rejected(
            mutated(lambda r: r["provenance"].update(origin="llm_generated")),
            ORIGIN_LLM_GENERATED,
        )

    def test_non_arabic_language(self) -> None:
        self.assert_rejected(
            mutated(lambda r: r.update(language="en")),
            LANGUAGE_NOT_ARABIC,
        )

    def test_unsuitable_quality(self) -> None:
        self.assert_rejected(
            mutated(lambda r: r["quality"].update(suitable=False)),
            QUALITY_UNSUITABLE,
        )


class MultipleReasonsTests(unittest.TestCase):
    def test_multiple_blocking_reasons_all_reported(self) -> None:
        def ruin(rec: dict) -> None:
            rec["provenance"]["origin"] = "machine_translated"
            rec["license"]["allowsUse"] = False
            rec["scrubStatus"]["result"] = "failed"
            rec["quality"]["suitable"] = False

        result = evaluate(mutated(ruin), CURRENT_VERSION)
        self.assertEqual(result.decision, Decision.REJECTED)
        self.assertFalse(result.build_eligible)
        for code in (
            ORIGIN_MACHINE_TRANSLATED,
            LICENSE_PROHIBITS_USE,
            SCRUB_FAILED,
            QUALITY_UNSUITABLE,
        ):
            self.assertIn(code, result.reasons)

    def test_mixed_rejected_and_deferred_reasons_reported(self) -> None:
        def ruin(rec: dict) -> None:
            rec["provenance"]["origin"] = "llm_generated"
            rec["license"]["allowsUse"] = None

        result = evaluate(mutated(ruin), CURRENT_VERSION)
        self.assertEqual(result.decision, Decision.REJECTED)
        self.assertIn(ORIGIN_LLM_GENERATED, result.reasons)
        self.assertIn(LICENSE_EVIDENCE_MISSING, result.reasons)


class BuildEligibilityInvariantTests(unittest.TestCase):
    def test_only_accepted_is_build_eligible(self) -> None:
        variants = [
            complete_record(),
            mutated(lambda r: r["license"].update(allowsUse=None)),
            mutated(lambda r: r["license"].update(allowsUse=False)),
            mutated(lambda r: r["scrubStatus"].update(result="failed")),
            mutated(lambda r: r["scrubStatus"].update(result="not_run")),
            mutated(lambda r: r["provenance"].update(origin="machine_translated")),
            mutated(lambda r: r["quality"].update(assessed=False)),
            mutated(lambda r: r["quality"].update(suitable=False)),
        ]
        for rec in variants:
            result = evaluate(rec, CURRENT_VERSION)
            self.assertEqual(
                result.build_eligible,
                result.decision is Decision.ACCEPTED,
                f"invariant broken for reasons={result.reasons}",
            )


if __name__ == "__main__":
    unittest.main()
