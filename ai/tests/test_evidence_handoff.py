"""Verify approved evidence handoff with fictional privacy substitutes."""

import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import ServiceError
from rasid_ai.retrieval_evidence import (
    build_retrieval_handoff, retrieve_claim_evidence,
)
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class EvidenceHandoffTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.scrubber = Mock(return_value="Fictional scrubbed evidence")

    async def batch(self, count=1, **changes):
        payloads = [{
            "sourceType": "KnowledgeBase",
            "title": f"Fictional source {i}",
            "url": None,
            "text": "FICTIONAL_PRIVATE_EVIDENCE",
            **changes,
        } for i in range(count)]
        retriever = AsyncMock()
        retriever.retrieve.return_value = payloads
        return await retrieve_claim_evidence(
            "Fictional claim", scrubber=lambda text: text,
            embed_query=AsyncMock(return_value=[1, 0, -1]),
            retriever=retriever, limit=max(count, 1),
            score_threshold=None, timeout_seconds=1,
        )

    def handoff(self, batch, selection=None, **overrides):
        options = dict(
            source_is_approved=lambda payload: True,
            evidence_scrubber=self.scrubber,
        )
        options.update(overrides)
        return build_retrieval_handoff(
            self.contract, batch,
            batch.select([0]) if selection is None else selection,
            **options,
        )

    async def test_selected_text_is_scrubbed_and_bound_to_source(self):
        result = self.handoff(await self.batch())
        self.assertEqual(result.evidence[0].text, "Fictional scrubbed evidence")
        self.assertEqual(result.evidence[0].retrieval_index, 0)
        self.assertEqual(result.evidence[0].source_index, 0)
        self.scrubber.assert_called_once_with("FICTIONAL_PRIVATE_EVIDENCE")
        self.assertNotIn("FICTIONAL_PRIVATE", repr(result) + repr(result.evidence))

    async def test_unapproved_source_stops_before_evidence_scrubbing(self):
        with self.assertRaises(ServiceError):
            self.handoff(
                await self.batch(), source_is_approved=lambda payload: False
            )
        self.scrubber.assert_not_called()

    async def test_missing_or_failing_scrubber_prevents_handoff(self):
        def failing(text):
            raise ValueError("FICTIONAL_PRIVATE_ERROR")

        batch = await self.batch()
        for scrubber in (None, failing, lambda text: None):
            with self.assertRaises(ServiceError) as caught:
                self.handoff(batch, evidence_scrubber=scrubber)
            self.assertEqual(caught.exception.code, "pii_scrub_failed")

    async def test_trimmed_source_text_is_not_handed_off(self):
        batch = await self.batch(9)
        result = self.handoff(batch, batch.select(list(range(9))))
        self.assertEqual(len(result.sources), 8)
        self.assertEqual(len(result.evidence), 8)
        self.assertTrue(result.sources_trimmed)
        self.assertEqual(self.scrubber.call_count, 8)
        self.assertEqual(
            [e.source_index for e in result.evidence], list(range(8))
        )

    async def test_duplicate_selection_does_not_duplicate_evidence(self):
        batch = await self.batch()
        result = self.handoff(batch, batch.select([0, 0]))
        self.assertEqual(len(result.evidence), 1)
        self.scrubber.assert_called_once()

    async def test_cross_request_selection_is_rejected(self):
        first = await self.batch()
        second = await self.batch()
        with self.assertRaises(ServiceError):
            self.handoff(second, first.select([0]))
        self.scrubber.assert_not_called()

    async def test_empty_selection_needs_no_approval_or_scrubber(self):
        batch = await self.batch(0)
        result = self.handoff(
            batch, batch.select([]),
            source_is_approved=None, evidence_scrubber=None,
        )
        self.assertEqual(result.sources, [])
        self.assertEqual(result.evidence, ())
        self.assertFalse(result.sources_trimmed)

    async def test_user_report_uses_generic_source_title(self):
        batch = await self.batch(
            sourceType="UserReports", title="FICTIONAL_PRIVATE_REPORT"
        )
        result = self.handoff(
            batch, user_reports_title="بلاغات مستخدمين مجهولي الهوية تمت مراجعتها"
        )
        self.assertEqual(
            result.sources[0]["title"], "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها"
        )
        self.assertEqual(result.evidence[0].source_index, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
