"""Exercise real offline research helpers through the agent."""

import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import ServiceError
from rasid_ai.fact_researcher import research_facts
from rasid_ai.retrieval_evidence import inspect_retrieval_candidates
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class FactResearchHandoffTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.embed = AsyncMock(return_value=[1, 0, -1])
        self.retriever = AsyncMock()
        self.payload = {
            "sourceType": "KnowledgeBase",
            "title": "Fictional source",
            "url": None,
            "text": "FICTIONAL_PRIVATE_EVIDENCE",
        }
        self.retriever.retrieve.return_value = [self.payload]
        self.evidence_scrubber = Mock(return_value="Fictional cleaned evidence")

    async def research(self, claims=None, **overrides):
        options = dict(
            contract=ResponseContract(ROOT / "openapi.yaml"),
            scrubber=lambda text: "Fictional cleaned claim",
            evidence_scrubber=self.evidence_scrubber,
            embed_query=self.embed,
            retriever=self.retriever,
            select_evidence=lambda batch: batch.select([
                candidate.index
                for candidate in inspect_retrieval_candidates(batch)
                if candidate.text == "FICTIONAL_PRIVATE_EVIDENCE"
            ]),
            source_is_approved=lambda payload: True,
            limit=3,
            score_threshold=None,
            timeout_seconds=1,
        )
        options.update(overrides)
        return await research_facts(
            ["FICTIONAL_PRIVATE_CLAIM"] if claims is None else claims, **options
        )

    async def test_selected_scrubbed_text_reaches_internal_result(self):
        result = await self.research()
        self.assertEqual(result.status, "Succeeded")
        item = result.evidence[0]
        self.assertEqual(
            (item.position, item.retrieval_index, item.source_index),
            (0, 0, 0),
        )
        self.assertEqual(item.text, "Fictional cleaned evidence")
        self.embed.assert_awaited_once_with("Fictional cleaned claim")
        self.assertNotIn("FICTIONAL_PRIVATE", repr(result) + repr(result.evidence))
        self.assertEqual(result.citations[0].source_indices, (0,))

    async def test_missing_evidence_scrubber_fails_closed(self):
        with self.assertRaises(ServiceError) as caught:
            await self.research(evidence_scrubber=None)
        self.assertEqual(caught.exception.code, "pii_scrub_failed")

    async def test_unapproved_evidence_is_not_returned(self):
        result = await self.research(source_is_approved=lambda payload: False)
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.sources, [])
        self.assertEqual(result.evidence, ())
        self.evidence_scrubber.assert_not_called()

    async def test_cross_claim_duplicates_retain_each_claim_evidence(self):
        result = await self.research(["First", "Second"])
        self.assertEqual(len(result.sources), 1)
        self.assertEqual(
            [(e.position, e.source_index) for e in result.evidence],
            [(0, 0), (1, 0)],
        )

    async def test_global_source_trimming_removes_orphan_evidence(self):
        self.retriever.retrieve.side_effect = [
            [{**self.payload, "title": f"Fictional source {i}"}]
            for i in range(9)
        ]
        result = await self.research(["Fictional claim"] * 9)
        self.assertEqual(len(result.sources), 8)
        self.assertEqual(len(result.evidence), 8)
        self.assertTrue(result.citations[-1].sources_trimmed)
        self.assertEqual(result.citations[-1].source_indices, ())
        self.assertTrue(all(
            0 <= e.source_index < len(result.sources)
            for e in result.evidence
        ))


if __name__ == "__main__":
    unittest.main(verbosity=2)
