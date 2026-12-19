"""Verify offline RAG orchestration without selecting a Fact Check provider."""

import asyncio
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.fact_research_rag import RagClaimResult
from rasid_ai.fact_researcher import research_facts
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class FactResearcherTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.source = {
            "type": "KnowledgeBase",
            "title": "Fictional approved source",
            "url": None,
        }

    async def research(self, claims=None, **overrides):
        options = dict(
            contract=self.contract,
            scrubber=lambda text: "Fictional scrubbed claim",
            embed_query=AsyncMock(return_value=[1, 0, -1]),
            retriever=None,
            select_evidence=lambda batch: batch.select([]),
            source_is_approved=None,
            limit=3,
            score_threshold=None,
            timeout_seconds=1,
        )
        options.update(overrides)
        return await research_facts(
            ["Fictional first", "Fictional second"] if claims is None else claims,
            **options,
        )

    async def test_no_claims_skips_without_retrieval(self):
        with patch("rasid_ai.fact_researcher.research_rag_claim") as call:
            result = await self.research([])
        self.assertEqual(result.status, "Skipped")
        self.assertEqual(result.sources, [])
        call.assert_not_called()

    async def test_success_deduplicates_sources_without_a_verdict(self):
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(return_value=RagClaimResult([self.source])),
        ) as call:
            result = await self.research()
        self.assertEqual(result.status, "Succeeded")
        self.assertEqual(result.sources, [self.source])
        self.assertEqual(call.await_count, 2)
        self.assertFalse(hasattr(result, "verdict"))
        self.assertEqual(repr(result), "<FactResearchResult content redacted>")

    async def test_failed_claim_preserves_other_claim_evidence(self):
        outcomes = [
            RagClaimResult([self.source]),
            ServiceError("ai_unavailable"),
            RagClaimResult([]),
        ]
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(side_effect=outcomes),
        ) as call:
            result = await self.research(["First", "Second", "Third"])
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.sources, [self.source])
        self.assertEqual(result.error_code, "ai_unavailable")
        self.assertEqual(result.failures[0].position, 1)
        self.assertEqual(call.await_count, 3)

    async def test_service_wide_errors_stop_later_claims(self):
        errors = [
            ServiceError("pii_scrub_failed"),
            ServiceError("rate_limited"),
            InvalidModelOutput(),
        ]
        errors[1].retry_after = "12"
        for error in errors:
            with self.subTest(code=error.code):
                with patch(
                    "rasid_ai.fact_researcher.research_rag_claim",
                    new=AsyncMock(side_effect=error),
                ) as call:
                    with self.assertRaises(ServiceError) as caught:
                        await self.research()
                self.assertIs(caught.exception, error)
                self.assertEqual(call.await_count, 1)

    async def test_total_deadline_stops_later_claims(self):
        async def blocked(*args, **kwargs):
            await asyncio.Event().wait()

        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(side_effect=blocked),
        ) as call:
            result = await self.research(timeout_seconds=0.01)
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_timeout")
        self.assertEqual(call.await_count, 1)

    async def test_cancellation_is_not_isolated(self):
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(side_effect=asyncio.CancelledError()),
        ) as call:
            with self.assertRaises(asyncio.CancelledError):
                await self.research()
        self.assertEqual(call.await_count, 1)

    async def test_real_scrub_gate_stops_embedding_and_retrieval(self):
        embed = AsyncMock()
        retriever = AsyncMock()
        with self.assertRaises(ServiceError) as caught:
            await self.research(
                scrubber=None, embed_query=embed, retriever=retriever
            )
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        embed.assert_not_called()
        retriever.retrieve.assert_not_called()

    async def test_invalid_claim_list_stops_before_retrieval(self):
        with patch("rasid_ai.fact_researcher.research_rag_claim") as call:
            for claims in ("claim", [None], [""], ["valid", 3]):
                with self.subTest(kind=type(claims).__name__):
                    with self.assertRaises(ServiceError):
                        await self.research(claims)
            call.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
