"""Verify minimized feed calls and source handling using offline substitutes."""

import unittest
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import ProviderRateLimited
from rasid_ai.response_contract import ResponseContract
from rasid_ai.threat_feed import (
    StubThreatFeedClient, ThreatFeedClient, lookup_threat_sources,
)
from test_contract import AI_ROOT


class ThreatFeedTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = ResponseContract(AI_ROOT / "openapi.yaml")
        self.client = AsyncMock(spec=ThreatFeedClient)
        self.source = {
            "type": "ThreatFeed",
            "title": "Fictional feed source",
            "url": "https://feed.example/source-page",
        }
        self.client.lookup.return_value = [self.source]

    async def lookup(self, **overrides):
        arguments = dict(
            client=self.client, contract=self.contract, timeout_seconds=1
        )
        arguments.update(overrides)
        return await lookup_threat_sources(
            "https://Example.ORG/path?fictional=private#part", **arguments
        )

    async def test_only_minimized_indicator_reaches_client(self):
        result = await self.lookup()
        self.client.lookup.assert_awaited_once_with(
            url_indicator="https://example.org/path"
        )
        self.assertEqual(result, [self.source])

    async def test_no_results_means_no_evidence_not_safe(self):
        self.client.lookup.return_value = []
        self.assertEqual(await self.lookup(), [])

    async def test_unconfigured_client_is_unavailable(self):
        with self.assertRaises(ServiceError) as caught:
            await self.lookup(client=None)
        self.assertEqual(caught.exception.code, "ai_unavailable")

    async def test_target_echo_and_wrong_source_type_are_rejected(self):
        for candidate in (
            {**self.source, "url": "https://example.org/path"},
            {**self.source, "type": "KnowledgeBase"},
        ):
            with self.subTest(candidate=candidate):
                self.client.lookup.return_value = [candidate]
                with self.assertRaises(ServiceError) as caught:
                    await self.lookup()
                self.assertEqual(caught.exception.code, "internal_error")

    async def test_throttling_preserves_safe_retry_guidance(self):
        self.client.lookup.side_effect = ProviderRateLimited("30")
        with self.assertRaises(ServiceError) as caught:
            await self.lookup()
        self.assertEqual(caught.exception.code, "rate_limited")
        self.assertEqual(caught.exception.retry_after, "30")

    async def test_sources_are_deduplicated(self):
        self.client.lookup.return_value = [self.source, dict(self.source)]
        self.assertEqual(await self.lookup(), [self.source])

    async def test_offline_stub_does_not_retain_indicator(self):
        client = StubThreatFeedClient([[self.source]])
        indicator = "https://fictional-private-indicator.example/"
        result = await client.lookup(url_indicator=indicator)
        self.assertEqual(result, [self.source])
        self.assertEqual(client.call_count, 1)
        self.assertNotIn(indicator, repr(vars(client)))
        self.assertEqual(repr(client), "<StubThreatFeedClient offline>")


if __name__ == "__main__":
    unittest.main(verbosity=2)
