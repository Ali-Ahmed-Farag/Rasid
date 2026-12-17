"""Test link-agent integration with offline feeds and transport fixtures."""

import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.fetch_addresses import FetchTransportError, FetchTimeoutError
from rasid_ai.fetch_http import FetchResponse
from rasid_ai.link_checker import check_links
from rasid_ai.llm_adapter import ProviderRateLimited, ProviderUnavailable
from rasid_ai.response_contract import ResponseContract
from rasid_ai.safe_fetcher import FetchPolicy
from rasid_ai.threat_feed import ThreatFeedClient
from test_contract import AI_ROOT


class LinkCheckerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = ResponseContract(AI_ROOT / "openapi.yaml")
        self.policy = FetchPolicy(
            allowed_ports=frozenset({80, 443}),
            allowed_media_types=frozenset({"text/plain"}),
            dns_timeout_seconds=1,
            connect_timeout_seconds=1,
            exchange_timeout_seconds=1,
            total_timeout_seconds=2,
            max_header_bytes=1024,
            max_body_bytes=64,
        )
        self.feed = AsyncMock(spec=ThreatFeedClient)
        self.source = {
            "type": "ThreatFeed", "title": "Fictional feed",
            "url": "https://feed.example/source",
        }
        self.feed.lookup.return_value = [self.source]
        self.fetch = AsyncMock(return_value=FetchResponse(
            200, (), b"fictional-private-page-sentinel"
        ))

    async def check(self, **overrides):
        arguments = dict(
            input_url="https://example.org/path?fictional=private",
            extracted_links=[],
            feed_client=self.feed,
            contract=self.contract,
            fetch_policy=self.policy,
            timeout_seconds=5,
            feed_timeout_seconds=1,
            unsafe_link_status="Failed",
        )
        arguments.update(overrides)
        return await check_links(**arguments)

    async def test_no_links_skips_without_fetch_or_feed(self):
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check(input_url=None)
        self.assertEqual(result.status, "Skipped")
        self.fetch.assert_not_called()
        self.feed.lookup.assert_not_called()

    async def test_success_checks_at_most_three_and_minimizes_feed_input(self):
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check(extracted_links=[
                f"https://other.example/{index}" for index in range(5)
            ])
        self.assertEqual(result.status, "Succeeded")
        self.assertEqual(self.fetch.await_count, 3)
        self.assertEqual(self.feed.lookup.await_count, 3)
        self.assertEqual(
            self.fetch.await_args_list[0].args[0],
            "https://example.org/path?fictional=private",
        )
        self.assertEqual(
            self.feed.lookup.await_args_list[0].kwargs,
            {"url_indicator": "https://example.org/path"},
        )
        self.assertEqual(result.sources, [self.source])

    async def test_nonpublic_dns_never_connects_or_queries_feed(self):
        # Exercise the actual fetcher orchestration, not a fetch_url substitute.
        with patch(
            "rasid_ai.safe_fetcher.resolve_target",
            AsyncMock(return_value=("127.0.0.1",)),
        ), patch(
            "rasid_ai.safe_fetcher.open_pinned_connection", AsyncMock()
        ) as connect:
            result = await self.check()
        self.assertEqual(result.status, "Failed")
        self.assertTrue(result.unsafe_blocked)
        connect.assert_not_called()
        self.feed.lookup.assert_not_called()

    async def test_feed_failure_is_isolated(self):
        self.feed.lookup.side_effect = ProviderUnavailable()
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check()
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_unavailable")

    async def test_feed_throttling_preserves_service_error(self):
        self.feed.lookup.side_effect = ProviderRateLimited("30")
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            with self.assertRaises(ServiceError) as caught:
                await self.check()
        self.assertEqual(caught.exception.code, "rate_limited")
        self.assertEqual(caught.exception.retry_after, "30")

    async def test_page_content_is_not_in_agent_result(self):
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check()
        self.assertEqual(repr(result), "<LinkAnalysis content redacted>")
        self.assertNotIn(
            "fictional-private-page-sentinel",
            repr(result.structural) + repr(result.sources),
        )
        self.assertEqual(
            set(result.structural[0]),
            {"scheme", "host", "http_status", "redirect_count"}
        )

    async def test_cancellation_is_preserved(self):
        self.fetch.side_effect = asyncio.CancelledError()
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            with self.assertRaises(asyncio.CancelledError):
                await self.check()
        self.feed.lookup.assert_not_called()


    async def test_transport_failure_does_not_label_target_unsafe(self):
        self.fetch.side_effect = FetchTransportError()
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check()
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_unavailable")
        self.assertFalse(result.unsafe_blocked)
        self.feed.lookup.assert_not_called()

    async def test_fetch_timeout_does_not_label_target_unsafe(self):
        self.fetch.side_effect = FetchTimeoutError()
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check()
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_timeout")
        self.assertFalse(result.unsafe_blocked)
        self.feed.lookup.assert_not_called()

    async def test_actual_fetcher_preserves_typed_dns_failure(self):
        with patch(
            "rasid_ai.safe_fetcher.resolve_target",
            AsyncMock(side_effect=FetchTransportError()),
        ), patch(
            "rasid_ai.safe_fetcher.open_pinned_connection", AsyncMock()
        ) as connect:
            result = await self.check()
        self.assertEqual(result.error_code, "ai_unavailable")
        self.assertFalse(result.unsafe_blocked)
        connect.assert_not_called()
        self.feed.lookup.assert_not_called()


    async def test_partial_evidence_survives_later_feed_failure(self):
        self.feed.lookup.side_effect = [
            [self.source], ProviderUnavailable()
        ]
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check(
                extracted_links=["https://other.example/next"]
            )
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_unavailable")
        self.assertEqual(result.sources, [self.source])
        self.assertEqual(len(result.structural), 2)

    async def test_agent_deadline_stops_fetch_wait(self):
        async def blocked_fetch(*args, **kwargs):
            await asyncio.Event().wait()

        self.fetch.side_effect = blocked_fetch
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check(timeout_seconds=0.02)
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_timeout")
        self.assertFalse(result.unsafe_blocked)
        self.feed.lookup.assert_not_called()

    async def test_feed_timeout_preserves_structural_evidence(self):
        async def blocked_lookup(**kwargs):
            await asyncio.Event().wait()

        self.feed.lookup.side_effect = blocked_lookup
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check(feed_timeout_seconds=0.01)
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_timeout")
        self.assertEqual(len(result.structural), 1)
        self.assertFalse(result.unsafe_blocked)

    async def test_cancellation_during_feed_wait_is_preserved(self):
        self.feed.lookup.side_effect = asyncio.CancelledError()
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            with self.assertRaises(asyncio.CancelledError):
                await self.check()

    async def test_redirect_count_is_structural_metadata_only(self):
        self.fetch.return_value = FetchResponse(
            200, (), b"fictional-private-page-sentinel",
            redirect_count=2,
        )
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            result = await self.check()
        self.assertEqual(result.structural[0]["redirect_count"], 2)
        self.assertEqual(result.status, "Succeeded")

    async def test_explicit_unsafe_label_is_not_a_production_default(self):
        with patch(
            "rasid_ai.safe_fetcher.resolve_target",
            AsyncMock(return_value=("127.0.0.1",)),
        ):
            result = await self.check(unsafe_link_status="Skipped")
        self.assertEqual(result.status, "Skipped")
        self.assertTrue(result.unsafe_blocked)
        self.feed.lookup.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
