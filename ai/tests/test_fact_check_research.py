"""Exercise lookup, interpretation and handoff with fictional adapters."""

import asyncio
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import ServiceError
from rasid_ai.fact_check import FactCheckClient, FactCheckReply
from rasid_ai.fact_check_evidence import FactCheckCandidate
from rasid_ai.fact_check_research import research_fact_check_claim

from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class FactCheckResearchTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = AsyncMock(spec=FactCheckClient)
        self.client.lookup_claim.return_value = FactCheckReply("Fictional response")
        self.candidate = FactCheckCandidate(
            text="FICTIONAL_PRIVATE_EVIDENCE",
            title="Fictional source", url=None,
            source_name="fictional-origin", license="fictional-license",
        )
        self.decoder = Mock(return_value=[self.candidate])
        self.evidence_scrubber = Mock(return_value="Fictional cleaned evidence")

    async def research(self, **overrides):
        options = dict(
            contract=ResponseContract(ROOT / "openapi.yaml"),
            scrubber=lambda text: "Fictional cleaned claim",
            client=self.client,
            decode_reply=self.decoder,
            select_candidates=lambda candidates: list(range(len(candidates))),
            source_is_approved=lambda candidate: (
                candidate.source_name == "fictional-origin"
                and candidate.license == "fictional-license"
            ),
            evidence_scrubber=self.evidence_scrubber,
            timeout_seconds=1,
            max_response_chars=100,
            max_candidates=12,
        )
        options.update(overrides)
        return await research_fact_check_claim(
            "FICTIONAL_PRIVATE_CLAIM", **options
        )

    async def test_only_scrubbed_claim_and_evidence_cross_their_boundaries(self):
        result = await self.research()
        self.client.lookup_claim.assert_awaited_once_with(
            claim="Fictional cleaned claim"
        )
        self.assertEqual(result.sources, [{
            "type": "FactCheck", "title": "Fictional source", "url": None,
        }])
        self.assertEqual(result.evidence[0].text, "Fictional cleaned evidence")
        self.assertEqual(result.evidence[0].source_index, 0)
        self.assertNotIn(
            "FICTIONAL_PRIVATE", repr(result) + repr(result.evidence)
        )

    async def test_privacy_failure_prevents_provider_call(self):
        for overrides in ({"scrubber": None}, {"evidence_scrubber": None}):
            with self.assertRaises(ServiceError) as caught:
                await self.research(**overrides)
            self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.lookup_claim.assert_not_called()

    async def test_unapproved_and_unknown_selections_cannot_become_sources(self):
        for overrides in (
            {"source_is_approved": lambda candidate: False},
            {"select_candidates": lambda candidates: [1]},
            {"select_candidates": lambda candidates: [True]},
        ):
            with self.assertRaises(ServiceError):
                await self.research(**overrides)
        self.evidence_scrubber.assert_not_called()

    async def test_empty_provider_results_produce_no_evidence(self):
        self.decoder.return_value = []
        result = await self.research()
        self.assertEqual(result.sources, [])
        self.assertEqual(result.evidence, ())

    async def test_deduplication_and_source_cap_preserve_valid_indices(self):
        self.decoder.return_value = [
            FactCheckCandidate(
                text="Fictional evidence",
                title=f"Fictional source {i}", url=None,
                source_name="fictional-origin", license="fictional-license",
            ) for i in range(9)
        ]
        result = await self.research(
            select_candidates=lambda candidates: [0, 0] + list(range(1, 9))
        )
        self.assertEqual(len(result.sources), 8)
        self.assertEqual(len(result.evidence), 8)
        self.assertTrue(result.sources_trimmed)
        self.assertEqual(
            [e.source_index for e in result.evidence], list(range(8))
        )

    async def test_decoder_elapsed_time_counts_toward_deadline(self):
        def slow(text):
            time.sleep(0.03)
            return [self.candidate]

        with self.assertRaises(ServiceError) as caught:
            await self.research(decode_reply=slow, timeout_seconds=0.02)
        self.assertEqual(caught.exception.code, "ai_timeout")
        self.evidence_scrubber.assert_not_called()

    async def test_cancellation_and_throttling_are_preserved(self):
        self.client.lookup_claim.side_effect = asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await self.research()
        error = ServiceError("rate_limited")
        error.retry_after = "12"
        self.client.lookup_claim.side_effect = error
        with self.assertRaises(ServiceError) as caught:
            await self.research()
        self.assertIs(caught.exception, error)

    async def test_evidence_scrub_failure_returns_no_handoff(self):
        self.evidence_scrubber.side_effect = RuntimeError("FICTIONAL_PRIVATE")
        with self.assertRaises(ServiceError) as caught:
            await self.research()
        self.assertEqual(caught.exception.code, "pii_scrub_failed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
