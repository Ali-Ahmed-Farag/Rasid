"""Verify claim attribution after ordered source deduplication and trimming."""

import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.fact_research_rag import RagClaimResult
from rasid_ai.fact_researcher import research_facts
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class FactResearchCitationTests(unittest.IsolatedAsyncioTestCase):
    async def run_agent(self, outcomes):
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(side_effect=outcomes),
        ):
            return await research_facts(
                ["Fictional claim"] * len(outcomes),
                contract=ResponseContract(ROOT / "openapi.yaml"),
                scrubber=lambda text: text,
                embed_query=AsyncMock(),
                retriever=None,
                select_evidence=lambda batch: batch.select([]),
                source_is_approved=None,
                limit=3,
                score_threshold=None,
                timeout_seconds=1,
            )

    def source(self, title, url=None):
        return {"type": "KnowledgeBase", "title": title, "url": url}

    async def test_shared_source_links_both_claims_to_retained_index(self):
        first = self.source("Fictional first", "https://example.org/source")
        alias = self.source("Fictional alternate title", first["url"])
        result = await self.run_agent([
            RagClaimResult([first]), RagClaimResult([alias])
        ])
        self.assertEqual(result.sources, [first])
        self.assertEqual(
            [(c.position, c.source_indices, c.sources_trimmed)
             for c in result.citations],
            [(0, (0,), False), (1, (0,), False)],
        )

    async def test_source_limit_never_leaves_dangling_indices(self):
        outcomes = [
            RagClaimResult([self.source(f"Fictional source {i}")])
            for i in range(9)
        ]
        result = await self.run_agent(outcomes)
        self.assertEqual(len(result.sources), 8)
        self.assertEqual(result.citations[-1].position, 8)
        self.assertEqual(result.citations[-1].source_indices, ())
        self.assertTrue(result.citations[-1].sources_trimmed)
        for citation in result.citations:
            self.assertTrue(all(
                0 <= index < len(result.sources)
                for index in citation.source_indices
            ))

    async def test_failed_claim_does_not_shift_later_attribution(self):
        result = await self.run_agent([
            ServiceError("ai_unavailable"),
            RagClaimResult([self.source("Fictional valid source")]),
        ])
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.failures[0].position, 0)
        self.assertEqual(result.citations[0].position, 1)
        self.assertEqual(result.citations[0].source_indices, (0,))

    async def test_empty_evidence_has_explicit_empty_claim_attribution(self):
        result = await self.run_agent([RagClaimResult([])])
        self.assertEqual(result.sources, [])
        self.assertEqual(result.citations[0].source_indices, ())
        self.assertFalse(result.citations[0].sources_trimmed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
