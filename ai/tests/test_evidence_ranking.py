"""Verify explicit ranking policy and approved-source integration."""

import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.evidence_ranking import rank_evidence_scores
from rasid_ai.fact_research_rag import research_rag_claim
from rasid_ai.retrieval_evidence import inspect_retrieval_candidates
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class EvidenceRankingTests(unittest.TestCase):
    def test_descending_scores_return_original_positions(self):
        self.assertEqual(
            rank_evidence_scores([0.2, 0.9, 0.5], limit=2, minimum_score=None),
            [1, 2],
        )

    def test_ties_preserve_original_order(self):
        self.assertEqual(
            rank_evidence_scores([0.5, 0.9, 0.5], limit=3, minimum_score=None),
            [1, 0, 2],
        )

    def test_threshold_is_inclusive_and_can_return_empty(self):
        self.assertEqual(
            rank_evidence_scores([0.4, 0.5], limit=3, minimum_score=0.5),
            [1],
        )
        self.assertEqual(
            rank_evidence_scores([0.4], limit=3, minimum_score=0.5), []
        )

    def test_empty_negative_and_unbounded_scores_have_no_hidden_defaults(self):
        self.assertEqual(
            rank_evidence_scores([], limit=2, minimum_score=None), []
        )
        self.assertEqual(
            rank_evidence_scores([-3, -1, 4], limit=3, minimum_score=None),
            [2, 1, 0],
        )

    def test_invalid_values_and_policy_are_sanitized(self):
        cases = [
            (None, 2, None),
            ([True], 2, None),
            ([float("nan")], 2, None),
            ([float("inf")], 2, None),
            (["FICTIONAL_PRIVATE_SCORE"], 2, None),
            ([1], True, None),
            ([1], 0, None),
            ([1], 2, True),
            ([1], 2, float("nan")),
        ]
        for scores, limit, threshold in cases:
            with self.subTest(limit=limit, threshold=threshold):
                with self.assertRaises(ServiceError) as caught:
                    rank_evidence_scores(
                        scores, limit=limit, minimum_score=threshold
                    )
                self.assertEqual(str(caught.exception), "internal_error")
                self.assertIsNone(caught.exception.__context__)

    def test_input_scores_are_not_mutated(self):
        scores = [0.2, 0.9, 0.5]
        original = list(scores)
        rank_evidence_scores(scores, limit=2, minimum_score=None)
        self.assertEqual(scores, original)


class EvidenceRankingIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def research(self, approved):
        retriever = AsyncMock()
        retriever.retrieve.return_value = [{
            "sourceType": "KnowledgeBase",
            "title": f"Fictional source {i}",
            "url": None,
            "text": text,
        } for i, text in enumerate((
            "Fictional other evidence", "Fictional matching evidence"
        ))]

        def select(batch):
            candidates = inspect_retrieval_candidates(batch)
            # Fictional test scores, not a production relevance model.
            scores = [
                0.9 if c.text == "Fictional matching evidence" else 0.1
                for c in candidates
            ]
            positions = rank_evidence_scores(
                scores, limit=1, minimum_score=0.5
            )
            return batch.select([candidates[p].index for p in positions])

        return await research_rag_claim(
            "Fictional claim",
            contract=ResponseContract(ROOT / "openapi.yaml"),
            scrubber=lambda text: "Fictional cleaned claim",
            evidence_scrubber=lambda text: "Fictional cleaned evidence",
            embed_query=AsyncMock(return_value=[1, 0, -1]),
            retriever=retriever,
            select_evidence=select,
            source_is_approved=lambda payload: approved,
            limit=3, score_threshold=None, timeout_seconds=1,
        )

    async def test_ranked_candidate_keeps_its_source_and_text_link(self):
        result = await self.research(True)
        self.assertEqual(result.sources[0]["title"], "Fictional source 1")
        self.assertEqual(result.evidence[0].retrieval_index, 1)
        self.assertEqual(result.evidence[0].source_index, 0)
        self.assertEqual(result.evidence[0].text, "Fictional cleaned evidence")

    async def test_high_score_does_not_bypass_source_approval(self):
        with self.assertRaises(ServiceError):
            await self.research(False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
