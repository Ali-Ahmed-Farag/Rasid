"""Verify request-local writer citations with fictional research results."""

import json
import unittest
from pathlib import Path
from unittest.mock import Mock

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.fact_researcher import FactResearchResult, ResearchEvidence
from rasid_ai.response_contract import ResponseContract
from rasid_ai.writer_evidence import (
    parse_bound_verdict, prepare_writer_evidence, resolve_writer_citations,
)

ROOT = Path(__file__).resolve().parents[1]


class WriterEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.research = FactResearchResult(
            "Succeeded",
            [{
                "type": "KnowledgeBase", "title": "Fictional source",
                "url": "https://example.org/source",
            }],
            [],
            evidence=(ResearchEvidence(
                0, 0, 0, "FICTIONAL_PRIVATE_EVIDENCE"
            ),),
        )
        self.scrubber = Mock(return_value="Fictional cleaned evidence")

    def snapshot(self, **overrides):
        options = dict(evidence_scrubber=self.scrubber, max_evidence=10)
        options.update(overrides)
        return prepare_writer_evidence(
            self.contract, self.research, **options
        )

    def raw(self, indices=None):
        return json.dumps({
            "verdict": "Suspicious", "category": "Scam",
            "confidence": 0.5, "summary": "Fictional summary",
            "reasons": [{
                "text": "Fictional reason",
                "evidence_indices": [0] if indices is None else indices,
            }],
        })

    def test_prompt_view_contains_only_scrubbed_text_and_positions(self):
        snapshot = self.snapshot()
        self.assertEqual(snapshot.prompt_evidence(), [{
            "evidence_index": 0, "text": "Fictional cleaned evidence",
        }])
        self.assertNotIn("example.org", str(snapshot.prompt_evidence()))
        self.assertEqual(
            repr(snapshot), "<WriterEvidenceSnapshot content redacted>"
        )

    def test_research_and_prompt_view_mutation_do_not_change_snapshot(self):
        snapshot = self.snapshot()
        self.research.sources[0]["title"] = "Changed"
        view = snapshot.prompt_evidence()
        view[0]["text"] = "Changed"
        citations = resolve_writer_citations(
            snapshot, parse_bound_verdict(self.raw(), snapshot)
        )
        self.assertEqual(citations.sources[0]["title"], "Fictional source")
        self.assertEqual(
            snapshot.prompt_evidence()[0]["text"], "Fictional cleaned evidence"
        )

    def test_other_request_snapshot_is_rejected(self):
        first = self.snapshot()
        second = self.snapshot()
        bound = parse_bound_verdict(self.raw(), first)
        with self.assertRaises(ServiceError):
            resolve_writer_citations(second, bound)

    def test_unknown_reference_is_invalid_model_output(self):
        with self.assertRaises(InvalidModelOutput):
            parse_bound_verdict(self.raw([1]), self.snapshot())

    def test_reasons_resolve_to_existing_sources_only(self):
        snapshot = self.snapshot()
        bound = parse_bound_verdict(self.raw(), snapshot)
        citations = resolve_writer_citations(snapshot, bound)
        self.assertEqual(citations.sources, self.research.sources)
        self.assertEqual(citations.reason_source_indices, ((0,),))
        self.assertEqual(repr(bound), "<BoundVerdict content redacted>")

    def test_missing_scrubber_prevents_snapshot(self):
        with self.assertRaises(ServiceError) as caught:
            self.snapshot(evidence_scrubber=None)
        self.assertEqual(caught.exception.code, "pii_scrub_failed")

    def test_invalid_linkage_and_limits_fail_before_scrub(self):
        self.research.evidence[0].__class__
        for maximum in (True, 0):
            with self.assertRaises(ServiceError):
                self.snapshot(max_evidence=maximum)
        invalid = FactResearchResult(
            "Succeeded", self.research.sources, [],
            evidence=(ResearchEvidence(0, 0, 9, "Fictional text"),),
        )
        with self.assertRaises(ServiceError):
            prepare_writer_evidence(
                self.contract, invalid,
                evidence_scrubber=self.scrubber, max_evidence=10,
            )
        self.scrubber.assert_not_called()

    def test_empty_evidence_can_be_snapshotted_without_a_provider_call(self):
        empty = FactResearchResult("Succeeded", [], [])
        snapshot = prepare_writer_evidence(
            self.contract, empty, evidence_scrubber=None, max_evidence=10
        )
        self.assertEqual(snapshot.prompt_evidence(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
