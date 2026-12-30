"""Verify inactive bilingual verdict parsing and evidence binding."""

import copy
import json
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from unittest.mock import Mock

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.fact_researcher import FactResearchResult, ResearchEvidence
from rasid_ai.response_contract import (
    BilingualDraftResponseContract,
    ResponseContract,
)
from rasid_ai.verdict_output import (
    BilingualText,
    parse_bilingual_verdict_output,
    parse_verdict_output,
)
from rasid_ai.verdict_policy import assess_verdict_support
from rasid_ai.writer_assembly import (
    EvidenceInsufficient,
    assemble_writer_response,
)
from rasid_ai.writer_evidence import (
    parse_bound_bilingual_verdict,
    parse_bound_verdict,
    prepare_writer_evidence,
    resolve_writer_citations,
)

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "drafts" / "1.1.0-draft"


class BilingualVerdictTests(unittest.TestCase):

    def setUp(self):
        self.contract = BilingualDraftResponseContract(
            DRAFT / "openapi.yaml"
        )
        self.source = {
            "type": "KnowledgeBase",
            "title": "Fictional source",
            "url": None,
        }
        self.research = FactResearchResult(
            "Succeeded",
            [self.source],
            [],
            evidence=(
                ResearchEvidence(0, 0, 0, "Fictional evidence"),
            ),
        )
        self.snapshot = self.make_snapshot()

        self.value = {
            "verdict": "Suspicious",
            "category": "Scam",
            "confidence": 0.5,
            "summary": {
                "ar": "ملخص تجريبي",
                "en": "Fictional summary",
            },
            "reasons": [{
                "text": {
                    "ar": "سبب تجريبي",
                    "en": "Fictional reason",
                },
                "evidence_indices": [0],
            }],
        }

        self.fields = json.loads(
            (DRAFT / "stub-responses" / "safe.json").read_text(
                encoding="utf-8"
            )
        )

    def make_snapshot(self):
        return prepare_writer_evidence(
            self.contract,
            self.research,
            evidence_scrubber=lambda text: text,
            max_evidence=3,
        )

    def parse(self, value=None, count=1):
        return parse_bilingual_verdict_output(
            json.dumps(self.value if value is None else value),
            evidence_count=count,
        )

    def bound(self):
        return parse_bound_bilingual_verdict(
            json.dumps(self.value), self.snapshot
        )

    def assess(self, **overrides):
        options = {
            "evidence_is_sufficient": lambda evidence, verdict: True,
            "reason_is_supported": lambda reason, evidence: True,
        }
        options.update(overrides)
        return assess_verdict_support(
            self.snapshot, self.bound(), **options
        )

    def assemble(self, **overrides):
        options = {
            "input_type": "text",
            "snapshot": self.snapshot,
            "bound": self.bound(),
            "evidence_is_sufficient": lambda evidence, verdict: True,
            "reason_is_supported": lambda reason, evidence: True,
        }
        options.update(overrides)
        return assemble_writer_response(
            self.contract, self.fields, **options
        )

    def test_valid_bilingual_draft(self):
        draft = self.parse()
        self.assertIsInstance(draft.summary, BilingualText)
        self.assertEqual(draft.summary.to_dict(), self.value["summary"])
        self.assertEqual(
            draft.reasons[0].text.to_dict(),
            self.value["reasons"][0]["text"],
        )
        self.assertEqual(draft.reasons[0].evidence_indices, (0,))
        self.assertEqual(draft.confidence, 0.5)

    def test_immutable_and_detached_explanations(self):
        draft = self.parse()
        with self.assertRaises(FrozenInstanceError):
            draft.summary.ar = "Changed"
        detached = draft.summary.to_dict()
        detached["ar"] = "Changed"
        self.assertEqual(draft.summary.ar, self.value["summary"]["ar"])
        self.assertNotIn("Fictional summary", repr(draft.summary))

    def test_active_parser_rejects_bilingual_output(self):
        with self.assertRaises(InvalidModelOutput):
            parse_verdict_output(
                json.dumps(self.value), evidence_count=1
            )

    def test_draft_parser_rejects_single_language_output(self):
        self.value["summary"] = "Single language"
        self.value["reasons"][0]["text"] = "Single reason"
        with self.assertRaises(InvalidModelOutput):
            self.parse()

    def test_exact_language_fields_required(self):
        invalid = (
            {"ar": "Text"},
            {"en": "Text"},
            {"ar": "Text", "en": "Text", "fr": "Text"},
            {"ar": "", "en": "Text"},
            {"ar": "Text", "en": "   "},
            {"ar": None, "en": "Text"},
            {"ar": "Text", "en": 123},
            ["Text", "Text"],
        )
        for pair in invalid:
            for field in ("summary", "reason"):
                with self.subTest(pair=pair, field=field):
                    value = copy.deepcopy(self.value)
                    if field == "summary":
                        value["summary"] = pair
                    else:
                        value["reasons"][0]["text"] = pair
                    with self.assertRaises(InvalidModelOutput):
                        self.parse(value)

    def test_independent_summary_limits(self):
        for language in ("ar", "en"):
            value = copy.deepcopy(self.value)
            value["summary"][language] = "😀" * 280
            self.parse(value)
            value["summary"][language] += "😀"
            with self.assertRaises(InvalidModelOutput):
                self.parse(value)

    def test_independent_reason_limits(self):
        for language in ("ar", "en"):
            value = copy.deepcopy(self.value)
            value["reasons"][0]["text"][language] = "😀" * 160
            self.parse(value)
            value["reasons"][0]["text"][language] += "😀"
            with self.assertRaises(InvalidModelOutput):
                self.parse(value)

    def test_invalid_display_text_in_either_language(self):
        for language in ("ar", "en"):
            for text in (
                "**Text**",
                "<b>Text</b>",
                "https://example.org",
                "www.example.org",
                "\x00Text",
            ):
                for field in ("summary", "reason"):
                    value = copy.deepcopy(self.value)
                    if field == "summary":
                        value["summary"][language] = text
                    else:
                        value["reasons"][0]["text"][language] = text
                    with self.assertRaises(InvalidModelOutput):
                        self.parse(value)

    def test_duplicate_nested_json_keys_are_rejected(self):
        raw = json.dumps(self.value).replace(
            '"en": "Fictional summary"',
            '"en": "First", "en": "Second"',
        )
        with self.assertRaises(InvalidModelOutput):
            parse_bilingual_verdict_output(raw, evidence_count=1)

    def test_invalid_evidence_references(self):
        for indices in ([1], [-1], [True], ["0"], [], [0, 0]):
            value = copy.deepcopy(self.value)
            value["reasons"][0]["evidence_indices"] = indices
            with self.assertRaises(InvalidModelOutput):
                self.parse(value)

    def test_extra_model_sources_and_reason_fields_rejected(self):
        value = dict(self.value, sources=[self.source])
        with self.assertRaises(InvalidModelOutput):
            self.parse(value)

        value = copy.deepcopy(self.value)
        value["reasons"][0]["source"] = self.source
        with self.assertRaises(InvalidModelOutput):
            self.parse(value)

    def test_invalid_confidence_and_category(self):
        for confidence in (True, -1, 2, float("nan"), float("inf")):
            with self.assertRaises(InvalidModelOutput):
                self.parse(dict(self.value, confidence=confidence))

        with self.assertRaises(InvalidModelOutput):
            self.parse(dict(self.value, category=None))

    def test_request_local_citation_mapping(self):
        citations = resolve_writer_citations(
            self.snapshot, self.bound()
        )
        self.assertEqual(citations.sources, [self.source])
        self.assertEqual(citations.reason_source_indices, ((0,),))

    def test_cross_request_binding_rejected_before_policy(self):
        other = self.make_snapshot()
        support = Mock(return_value=True)
        sufficient = Mock(return_value=True)

        with self.assertRaises(ServiceError):
            assess_verdict_support(
                other,
                self.bound(),
                reason_is_supported=support,
                evidence_is_sufficient=sufficient,
            )

        support.assert_not_called()
        sufficient.assert_not_called()

    def test_both_languages_receive_same_evidence(self):
        support = Mock(return_value=True)
        decision = self.assess(reason_is_supported=support)

        self.assertTrue(decision.proposed_verdict_allowed)
        self.assertEqual(support.call_count, 2)

        first, second = support.call_args_list
        self.assertEqual(
            first.args[0], self.value["reasons"][0]["text"]["ar"]
        )
        self.assertEqual(
            second.args[0], self.value["reasons"][0]["text"]["en"]
        )
        self.assertEqual(first.args[1], second.args[1])
        self.assertIsNot(first.args[1], second.args[1])

    def test_unsupported_language_removes_reason_pair(self):
        for language in ("ar", "en"):
            rejected = self.value["reasons"][0]["text"][language]
            sufficient = Mock(return_value=True)

            decision = self.assess(
                reason_is_supported=lambda text, evidence: (
                    text != rejected
                ),
                evidence_is_sufficient=sufficient,
            )

            self.assertFalse(decision.evidence_sufficient)
            self.assertEqual(decision.retained_reason_indices, ())
            sufficient.assert_not_called()

    def test_policy_mutation_cannot_change_other_language_evidence(self):
        seen = []

        def support(text, evidence):
            seen.append(evidence[0]["text"])
            evidence[0]["text"] = "Changed"
            return True

        self.assess(reason_is_supported=support)
        self.assertEqual(
            seen, ["Fictional evidence", "Fictional evidence"]
        )
        self.assertEqual(
            self.snapshot.prompt_evidence()[0]["text"],
            "Fictional evidence",
        )

    def test_assembly_preserves_pairs_and_shared_citations(self):
        result = self.assemble()
        response = result.response

        self.assertEqual(response["summary"], self.value["summary"])
        self.assertEqual(
            response["reasons"],
            [self.value["reasons"][0]["text"]],
        )
        self.assertEqual(response["sources"], [self.source])
        self.assertEqual(result.reason_source_indices, ((0,),))
        self.assertNotIn("reason_source_indices", response)
        self.contract.validate(response, input_type="text")

    def test_active_contract_rejects_bilingual_assembly(self):
        with self.assertRaises(ServiceError):
            assemble_writer_response(
                ResponseContract(ROOT / "openapi.yaml"),
                self.fields,
                input_type="text",
                snapshot=self.snapshot,
                bound=self.bound(),
                evidence_is_sufficient=lambda evidence, verdict: True,
                reason_is_supported=lambda reason, evidence: True,
            )

    def test_insufficient_evidence_and_explicit_unsure(self):
        result = self.assemble(
            evidence_is_sufficient=lambda evidence, verdict: False
        )

        response = result.response

        self.assertEqual(response["verdict"], "Unsure")
        self.assertIsNone(response["category"])
        self.assertEqual(response["confidence"], 0)
        self.assertEqual(response["reasons"], [])
        self.assertEqual(response["sources"], [])
        self.assertEqual(set(response["summary"]), {"ar", "en"})
        self.assertNotEqual(
            response["summary"], self.value["summary"]
        )

        self.value.update(
            verdict="Unsure",
            category=None,
            reasons=[],
        )

        second = self.assemble(
            evidence_is_sufficient=lambda evidence, verdict: False
        )

        self.assertEqual(
            response["summary"], second.response["summary"]
        )

        self.contract.validate(response, input_type="text")

    def test_filtered_bilingual_summary_is_fixed(self):
        self.value["reasons"].append({
            "text": {
                "ar": "سبب غير مدعوم",
                "en": "Unsupported reason",
            },
            "evidence_indices": [0],
        })

        result = self.assemble(
            reason_is_supported=lambda text, evidence: (
                text != "Unsupported reason"
            )
        )

        response = result.response

        self.assertEqual(response["verdict"], "Suspicious")
        self.assertEqual(len(response["reasons"]), 1)
        self.assertEqual(set(response["summary"]), {"ar", "en"})
        self.assertNotEqual(
            response["summary"], self.value["summary"]
        )
        self.assertEqual(result.reason_source_indices, ((0,),))

        self.contract.validate(response, input_type="text")

if __name__ == "__main__":
    unittest.main(verbosity=2)
