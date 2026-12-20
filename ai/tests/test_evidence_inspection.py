"""Verify local candidate inspection without granting source approval."""

import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.retrieval_evidence import (
    build_retrieval_sources,
    inspect_retrieval_candidates,
    retrieve_claim_evidence,
)
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class EvidenceInspectionTests(unittest.IsolatedAsyncioTestCase):
    async def batch(self, payloads):
        retriever = AsyncMock()
        retriever.retrieve.return_value = payloads
        return await retrieve_claim_evidence(
            "Fictional claim",
            scrubber=lambda text: "Fictional scrubbed claim",
            embed_query=AsyncMock(return_value=[1, 0, -1]),
            retriever=retriever,
            limit=3,
            score_threshold=None,
            timeout_seconds=1,
        )

    def payload(self, text):
        return {
            "sourceType": "KnowledgeBase",
            "title": "Fictional source",
            "url": None,
            "text": text,
            "private_fixture_id": "FICTIONAL_PRIVATE_ID",
        }

    async def test_text_and_positions_are_available_without_private_metadata(self):
        batch = await self.batch([
            self.payload("Fictional first text"),
            self.payload("Fictional second text"),
        ])
        candidates = inspect_retrieval_candidates(batch)
        self.assertEqual(
            [(c.index, c.text) for c in candidates],
            [(0, "Fictional first text"), (1, "Fictional second text")],
        )
        self.assertEqual(set(vars(candidates[0])), {"index", "text"})
        self.assertNotIn("FICTIONAL_PRIVATE_ID", repr(candidates))

    async def test_inspection_is_detached_and_candidates_are_immutable(self):
        payload = self.payload("Fictional original")
        batch = await self.batch([payload])
        payload["text"] = "Changed adapter payload"
        candidate = inspect_retrieval_candidates(batch)[0]
        self.assertEqual(candidate.text, "Fictional original")
        with self.assertRaises(FrozenInstanceError):
            candidate.text = "Changed candidate"
        self.assertEqual(
            inspect_retrieval_candidates(batch)[0].text, "Fictional original"
        )

    async def test_text_based_selection_still_requires_source_approval(self):
        batch = await self.batch([
            self.payload("Fictional irrelevant text"),
            self.payload("Fictional matching text"),
        ])
        selected = batch.select([
            c.index for c in inspect_retrieval_candidates(batch)
            if c.text == "Fictional matching text"
        ])
        contract = ResponseContract(ROOT / "openapi.yaml")
        with self.assertRaises(ServiceError):
            build_retrieval_sources(
                contract, batch, selected,
                source_is_approved=lambda payload: False,
            )
        sources = build_retrieval_sources(
            contract, batch, selected,
            source_is_approved=lambda payload: True,
        )
        self.assertEqual(sources, [{
            "type": "KnowledgeBase",
            "title": "Fictional source",
            "url": None,
        }])

    async def test_empty_batch_has_no_candidates(self):
        self.assertEqual(
            inspect_retrieval_candidates(await self.batch([])), ()
        )

    async def test_invalid_batch_and_text_are_rejected_without_content(self):
        for batch in (
            None,
            {},
            await self.batch([self.payload(None)]),
        ):
            with self.subTest(kind=type(batch).__name__):
                with self.assertRaises(ServiceError) as caught:
                    inspect_retrieval_candidates(batch)
                self.assertEqual(str(caught.exception), "internal_error")
                self.assertIsNone(caught.exception.__context__)

    async def test_candidate_representation_hides_evidence_text(self):
        batch = await self.batch([self.payload("FICTIONAL_PRIVATE_EVIDENCE")])
        candidate = inspect_retrieval_candidates(batch)[0]
        self.assertEqual(
            repr(candidate), "<RetrievalCandidate content redacted>"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
