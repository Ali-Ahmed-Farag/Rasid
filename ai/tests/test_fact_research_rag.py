"""Verify citation linkage and privacy with explicit fictional substitutes."""

import asyncio
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import ServiceError
from rasid_ai.fact_research_rag import research_rag_claim
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class FactResearchRagTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.payload = {
            "sourceType": "KnowledgeBase",
            "title": "Fictional approved source",
            "url": None,
            "text": "FICTIONAL_PRIVATE_EVIDENCE",
            "license": "fictional-approved-license",
        }
        # This is a retrieval substitute, not a DE schema or Qdrant adapter.
        self.retriever = Mock()
        self.retriever.retrieve = AsyncMock(return_value=[self.payload])
        self.embed = AsyncMock(return_value=[1, 0, -1])
        self.scrubber = Mock(return_value="Fictional scrubbed claim")

    async def research(self, **overrides):
        options = dict(
            contract=self.contract,
            scrubber=self.scrubber,
            evidence_scrubber=lambda text: "Fictional scrubbed evidence",
            embed_query=self.embed,
            retriever=self.retriever,
            select_evidence=lambda batch: batch.select([0]),
            source_is_approved=lambda payload: (
                payload["license"] == "fictional-approved-license"
            ),
            limit=3,
            score_threshold=None,
            timeout_seconds=1,
        )
        options.update(overrides)
        return await research_rag_claim(
            "FICTIONAL_PRIVATE_CLAIM", **options
        )

    async def test_scrubbed_query_returns_only_approved_public_fields(self):
        result = await self.research()
        self.embed.assert_awaited_once_with("Fictional scrubbed claim")
        self.assertEqual(result.sources, [{
            "type": "KnowledgeBase",
            "title": "Fictional approved source",
            "url": None,
        }])
        self.assertNotIn("FICTIONAL_PRIVATE", repr(result))
        self.assertNotIn("FICTIONAL_PRIVATE", str(result.sources))
        self.assertEqual(
            self.retriever.retrieve.await_args.kwargs["limit"], 3
        )

    async def test_scrub_failure_prevents_embedding_and_retrieval(self):
        with self.assertRaises(ServiceError) as caught:
            await self.research(scrubber=None)
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.embed.assert_not_called()
        self.retriever.retrieve.assert_not_called()

    async def test_empty_retrieval_produces_no_sources_or_verdict(self):
        self.retriever.retrieve.return_value = []
        result = await self.research(
            select_evidence=lambda batch: batch.select([]),
            source_is_approved=None,
        )
        self.assertEqual(result.sources, [])
        self.assertFalse(hasattr(result, "verdict"))

    async def test_unknown_or_cross_request_selection_is_rejected(self):
        with self.assertRaises(ServiceError):
            await self.research(
                select_evidence=lambda batch: batch.select([1])
            )

        selections = []
        await self.research(
            select_evidence=lambda batch: (
                selections.append(batch.select([0])) or selections[-1]
            )
        )
        with self.assertRaises(ServiceError):
            await self.research(select_evidence=lambda batch: selections[0])

    async def test_unapproved_source_cannot_become_a_citation(self):
        with self.assertRaises(ServiceError) as caught:
            await self.research(source_is_approved=lambda payload: False)
        self.assertEqual(caught.exception.code, "internal_error")

    async def test_selection_time_counts_toward_deadline(self):
        def slow_selection(batch):
            time.sleep(0.03)
            return batch.select([0])

        with self.assertRaises(ServiceError) as caught:
            await self.research(
                select_evidence=slow_selection, timeout_seconds=0.02
            )
        self.assertEqual(caught.exception.code, "ai_timeout")

    async def test_cancellation_and_retrieval_timeout_are_preserved(self):
        self.embed.side_effect = asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await self.research()

        async def blocked(text):
            await asyncio.Event().wait()

        self.embed.side_effect = blocked
        with self.assertRaises(ServiceError) as caught:
            await self.research(timeout_seconds=0.01)
        self.assertEqual(caught.exception.code, "ai_timeout")

    async def test_invalid_policy_prevents_retrieval_work(self):
        for overrides in (
            {"limit": True},
            {"limit": 0},
            {"score_threshold": float("nan")},
            {"select_evidence": None},
            {"timeout_seconds": 0},
        ):
            with self.subTest(overrides=overrides):
                with self.assertRaises(ServiceError):
                    await self.research(**overrides)
        self.scrubber.assert_not_called()
        self.embed.assert_not_called()
        self.retriever.retrieve.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
