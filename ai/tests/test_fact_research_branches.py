"""Verify optional Fact Check integration and branch-local failure isolation."""

import asyncio
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import AsyncMock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.fact_check import FactCheckReply, StubFactCheckClient
from rasid_ai.fact_check_evidence import FactCheckCandidate
from rasid_ai.fact_check_research import research_fact_check_claim
from rasid_ai.fact_research_rag import RagClaimResult
from rasid_ai.fact_researcher import research_facts
from rasid_ai.retrieval_evidence import SelectedEvidence
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class FactResearchBranchTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.rag_source = {
            "type": "KnowledgeBase", "title": "Fictional RAG source", "url": None,
        }
        self.fact_source = {
            "type": "FactCheck", "title": "Fictional Fact source", "url": None,
        }
        self.rag = RagClaimResult(
            [self.rag_source], (SelectedEvidence(0, 0, "Fictional RAG text"),)
        )
        self.fact = RagClaimResult(
            [self.fact_source], (SelectedEvidence(0, 0, "Fictional Fact text"),)
        )

    async def run_agent(self, fact, claims=None, **overrides):
        options = dict(
            contract=self.contract,
            scrubber=lambda text: "Fictional cleaned claim",
            evidence_scrubber=lambda text: "Fictional cleaned evidence",
            embed_query=AsyncMock(return_value=[1, 0, -1]),
            retriever=AsyncMock(),
            select_evidence=lambda batch: batch.select([]),
            source_is_approved=lambda payload: True,
            limit=3, score_threshold=None, timeout_seconds=1,
            fact_check_research=fact,
        )
        options.update(overrides)
        return await research_facts(
            ["Fictional claim"] if claims is None else claims, **options
        )

    async def test_both_branches_keep_origin_and_one_claim_citation(self):
        fact = AsyncMock(return_value=self.fact)
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(return_value=self.rag),
        ):
            result = await self.run_agent(fact)
        self.assertEqual(result.status, "Succeeded")
        self.assertEqual(result.sources, [self.rag_source, self.fact_source])
        self.assertEqual(
            [(e.origin, e.source_index) for e in result.evidence],
            [("rag", 0), ("fact_check", 1)],
        )
        self.assertEqual(len(result.citations), 1)
        self.assertEqual(result.citations[0].source_indices, (0, 1))

    async def test_rag_failure_does_not_prevent_fact_check(self):
        fact = AsyncMock(return_value=self.fact)
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(side_effect=ServiceError("ai_unavailable")),
        ):
            result = await self.run_agent(fact)
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.sources, [self.fact_source])
        self.assertEqual(result.failures[0].stage, "rag")
        fact.assert_awaited_once()

    async def test_fact_failure_preserves_rag_and_allows_later_claim(self):
        fact = AsyncMock(side_effect=[
            ServiceError("ai_unavailable"), self.fact,
        ])
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(return_value=self.rag),
        ) as rag:
            result = await self.run_agent(fact, ["First", "Second"])
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.failures[0].stage, "fact_check")
        self.assertEqual(rag.await_count, 2)
        self.assertEqual(fact.await_count, 2)
        self.assertEqual(len(result.sources), 2)

    async def test_throttling_preserves_error_and_stops_later_claims(self):
        error = ServiceError("rate_limited")
        error.retry_after = "12"
        fact = AsyncMock(side_effect=error)
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(return_value=self.rag),
        ) as rag:
            with self.assertRaises(ServiceError) as caught:
                await self.run_agent(fact, ["First", "Second"])
        self.assertIs(caught.exception, error)
        self.assertEqual(rag.await_count, 1)
        self.assertEqual(fact.await_count, 1)

    async def test_fact_timeout_preserves_prior_rag_evidence(self):
        async def blocked(*args, **kwargs):
            await asyncio.Event().wait()

        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(return_value=self.rag),
        ) as rag:
            result = await self.run_agent(
                blocked, ["First", "Second"], timeout_seconds=0.01
            )
        self.assertEqual(result.error_code, "ai_timeout")
        self.assertEqual(result.sources, [self.rag_source])
        self.assertEqual(rag.await_count, 1)

    async def test_cancellation_during_fact_check_is_preserved(self):
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(return_value=self.rag),
        ):
            with self.assertRaises(asyncio.CancelledError):
                await self.run_agent(
                    AsyncMock(side_effect=asyncio.CancelledError())
                )

    async def test_real_offline_lookup_uses_scrubbed_claim_and_evidence(self):
        client = StubFactCheckClient([FactCheckReply("Fictional wire response")])
        candidate = FactCheckCandidate(
            text="FICTIONAL_PRIVATE_EVIDENCE", title="Fictional Fact source",
            url=None, source_name="fictional", license="fictional",
        )
        seen_claims = []

        class RecordingClient:
            async def lookup_claim(self, *, claim):
                seen_claims.append(claim)
                return await client.lookup_claim(claim=claim)

        fact = partial(
            research_fact_check_claim,
            contract=self.contract,
            scrubber=lambda text: "Fictional cleaned claim",
            client=RecordingClient(),
            decode_reply=lambda text: [candidate],
            select_candidates=lambda candidates: [0],
            source_is_approved=lambda candidate: True,
            evidence_scrubber=lambda text: "Fictional cleaned evidence",
            max_response_chars=100,
            max_candidates=3,
        )
        with patch(
            "rasid_ai.fact_researcher.research_rag_claim",
            new=AsyncMock(return_value=RagClaimResult([])),
        ):
            result = await self.run_agent(fact, ["FICTIONAL_PRIVATE_CLAIM"])
        self.assertEqual(seen_claims, ["Fictional cleaned claim"])
        self.assertEqual(result.evidence[0].text, "Fictional cleaned evidence")
        self.assertEqual(result.evidence[0].origin, "fact_check")
        self.assertNotIn("FICTIONAL_PRIVATE", repr(result.evidence))

    async def test_invalid_optional_callback_prevents_work(self):
        with patch("rasid_ai.fact_researcher.research_rag_claim") as rag:
            with self.assertRaises(ServiceError):
                await self.run_agent("invalid")
            rag.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
