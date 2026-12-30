"""Verify writer assembly through the actual response contract."""

import copy
import json
import unittest
from pathlib import Path

from rasid_ai.errors import InvalidModelOutput
from rasid_ai.fact_researcher import FactResearchResult, ResearchEvidence
from rasid_ai.response_contract import ResponseContract
from rasid_ai.writer_assembly import (
    EvidenceInsufficient, assemble_writer_response,
)
from rasid_ai.writer_evidence import prepare_writer_evidence, parse_bound_verdict

ROOT = Path(__file__).resolve().parents[1]


class WriterAssemblyTests(unittest.TestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.fields = json.loads(
            (ROOT / "stub-responses/safe.json").read_text(encoding="utf-8")
        )
        self.source = {
            "type": "KnowledgeBase", "title": "Fictional actual source",
            "url": None,
        }
        research = FactResearchResult(
            "Succeeded", [self.source], [],
            evidence=(ResearchEvidence(0, 0, 0, "Fictional evidence"),),
        )
        self.snapshot = prepare_writer_evidence(
            self.contract, research,
            evidence_scrubber=lambda text: text, max_evidence=3,
        )
        self.value = {
            "verdict": "Suspicious", "category": "Scam", "confidence": 0.5,
            "summary": "Fictional summary",
            "reasons": [{
                "text": "Fictional supported reason", "evidence_indices": [0],
            }],
        }

    def assemble(self, **overrides):
        options = dict(
            input_type="text",
            snapshot=self.snapshot,
            bound=parse_bound_verdict(json.dumps(self.value), self.snapshot),
            evidence_is_sufficient=lambda evidence, verdict: True,
            reason_is_supported=lambda reason, evidence: True,
        )
        options.update(overrides)
        return assemble_writer_response(
            self.contract, self.fields, **options
        )

    def test_actual_schema_and_citation_mapping_are_preserved(self):
        result = self.assemble()
        response = result.response
        self.assertEqual(response["verdict"], "Suspicious")
        self.assertEqual(response["sources"], [self.source])
        self.assertEqual(response["reasons"], ["Fictional supported reason"])
        self.assertEqual(result.reason_source_indices, ((0,),))
        self.assertNotIn("reason_source_indices", response)
        self.assertNotIn("status", response)
        self.contract.validate(response, input_type="text")

    def test_model_or_analysis_source_fields_cannot_replace_bound_sources(self):
        self.fields["sources"] = [{
            "type": "KnowledgeBase", "title": "Fictional invented source",
            "url": None,
        }]
        self.assertEqual(self.assemble().response["sources"], [self.source])

    def test_insufficient_evidence_returns_safe_abstention(self):
        result = self.assemble(
            evidence_is_sufficient=lambda evidence, verdict: False
        )
        response = result.response
        self.assertEqual(response["verdict"], "Unsure")
        self.assertIsNone(response["category"])
        self.assertEqual(response["confidence"], 0)
        self.assertEqual(response["reasons"], [])
        self.assertEqual(response["sources"], [])
        self.assertNotEqual(response["summary"], self.value["summary"])
        self.assertEqual(self.value["verdict"], "Suspicious")
        self.assertEqual(result.reason_source_indices, ())
        self.contract.validate(response, input_type="text")

    def test_explicit_unsure_passes_existing_success_contract(self):
        self.value.update(
            verdict="Unsure", category=None, reasons=[]
        )
        result = self.assemble(
            evidence_is_sufficient=lambda evidence, verdict: False
        )
        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertIsNone(result.response["category"])
        self.assertEqual(result.response["confidence"], 0)
        self.assertEqual(result.response["sources"], [])
        self.assertEqual(result.response["reasons"], [])
        self.contract.validate(result.response, input_type="text")

    def test_unsupported_reason_returns_unsure(self):
        result = self.assemble(
            reason_is_supported=lambda reason, evidence: False
        )
        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertEqual(result.response["confidence"], 0)
        self.assertEqual(result.response["sources"], [])
        self.assertEqual(result.response["reasons"], [])
        self.assertEqual(result.reason_source_indices, ())

    def test_removed_reason_forces_fixed_summary(self):
        self.value["summary"] = "Fictional unsupported conclusion."

        self.value["reasons"].append({
            "text": "Unsupported reason",
            "evidence_indices": [0],
        })

        result = self.assemble(
            reason_is_supported=lambda text, evidence: (
                text != "Unsupported reason"
            )
        )

        response = result.response

        self.assertEqual(response["verdict"], "Suspicious")
        self.assertEqual(
            response["reasons"], ["Fictional supported reason"]
        )
        from rasid_ai.writer_assembly import FILTERED_SUMMARY_AR

        self.assertEqual(
            response["summary"], FILTERED_SUMMARY_AR
        )
        self.assertNotEqual(
            response["summary"], self.value["summary"]
        )
        self.assertEqual(result.reason_source_indices, ((0,),))

        self.contract.validate(response, input_type="text")

    def test_filtered_sources_are_rebuilt_from_retained_evidence(self):
        second = {
            "type": "KnowledgeBase",
            "title": "Removed fictional source",
            "url": None,
        }

        research = FactResearchResult(
            "Succeeded",
            [self.source, second],
            [],
            evidence=(
                ResearchEvidence(0, 0, 0, "Retained evidence"),
                ResearchEvidence(0, 1, 1, "Removed evidence"),
            ),
        )

        self.snapshot = prepare_writer_evidence(
            self.contract,
            research,
            evidence_scrubber=lambda text: text,
            max_evidence=3,
        )

        self.value["reasons"].append({
            "text": "Remove this reason",
            "evidence_indices": [1],
        })

        observed = []

        def sufficient(evidence, verdict):
            observed.extend(evidence)
            return True

        result = self.assemble(
            reason_is_supported=lambda text, evidence: (
                text != "Remove this reason"
            ),
            evidence_is_sufficient=sufficient,
        )

        self.assertEqual(result.response["sources"], [self.source])
        self.assertEqual(len(observed), 1)
        self.assertEqual(observed[0]["text"], "Retained evidence")
        self.assertEqual(result.reason_source_indices, ((0,),))

    def test_input_fields_are_not_mutated(self):
        original = copy.deepcopy(self.fields)
        result = self.assemble()
        result.response["extracted"]["claims"].append("Changed")
        self.assertEqual(self.fields, original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
