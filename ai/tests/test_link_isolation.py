"""Exercise selected-link failure positions with offline substitutes."""

import asyncio
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.fetch_addresses import (
    FetchDestinationBlocked, FetchPolicyError, FetchTimeoutError, FetchTransportError,
)
from rasid_ai.fetch_http import FetchResponse
from rasid_ai.link_checker import check_links
from rasid_ai.llm_adapter import ProviderRateLimited, ProviderUnavailable
from rasid_ai.response_contract import ResponseContract
from rasid_ai.safe_fetcher import FetchPolicy
from rasid_ai.sources import build_sources
from rasid_ai.threat_feed import ThreatFeedClient

ROOT = Path(__file__).resolve().parents[1]


class LinkIsolationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.urls = [
            f"https://target{i}.example/path" for i in range(3)
        ]
        self.sources = [{
            "type": "ThreatFeed",
            "title": f"Fictional source {i}",
            "url": f"https://feed.example/source/{i}",
        } for i in range(3)]

        self.response = FetchResponse(200, (), b"FICTIONAL_PRIVATE_BODY")
        self.fetch = AsyncMock(return_value=self.response)
        self.feed = AsyncMock(spec=ThreatFeedClient)
        self.feed.lookup.side_effect = self.valid_feed
        self.contract = ResponseContract(ROOT / "openapi.yaml")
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

    async def valid_feed(self, *, url_indicator):
        return [self.sources[self.urls.index(url_indicator)]]

    async def check(self, **overrides):
        options = dict(
            input_url=self.urls[0],
            extracted_links=self.urls[1:],
            feed_client=self.feed,
            contract=self.contract,
            fetch_policy=self.policy,
            timeout_seconds=5,
            feed_timeout_seconds=1,
            unsafe_link_status="Failed",
        )
        options.update(overrides)
        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            return await check_links(**options)

    async def test_fetch_transport_failure_at_each_position_keeps_other_sources(self):
        for failed in range(3):
            self.fetch.reset_mock()
            self.feed.reset_mock()

            async def fetch(url, *, policy):
                if self.urls.index(url) == failed:
                    raise FetchTransportError()
                return self.response

            self.fetch.side_effect = fetch
            with self.subTest(position=failed):
                result = await self.check()
                self.assertEqual(result.status, "Failed")
                self.assertEqual(
                    result.sources,
                    [s for i, s in enumerate(self.sources) if i != failed],
                )
                self.assertEqual(self.fetch.await_count, 3)
                self.assertEqual(self.feed.lookup.await_count, 2)
                self.assertEqual(result.failures[0].position, failed)
                self.assertEqual(result.failures[0].stage, "fetch")
                self.assertEqual(result.error_code, "ai_unavailable")
                self.assertFalse(result.unsafe_blocked)

    async def test_feed_failure_at_each_position_keeps_other_sources(self):
        for failed in range(3):
            self.fetch.reset_mock()
            self.feed.reset_mock()

            async def feed(*, url_indicator):
                if self.urls.index(url_indicator) == failed:
                    raise ProviderUnavailable()
                return await self.valid_feed(url_indicator=url_indicator)

            self.feed.lookup.side_effect = feed
            with self.subTest(position=failed):
                result = await self.check()
                self.assertEqual(
                    result.sources,
                    [s for i, s in enumerate(self.sources) if i != failed],
                )
                self.assertEqual(result.status, "Failed")
                self.assertEqual(self.fetch.await_count, 3)
                self.assertEqual(self.feed.lookup.await_count, 3)
                self.assertEqual(result.failures[0].position, failed)
                self.assertEqual(result.failures[0].stage, "feed")

    async def test_local_fetch_timeout_does_not_consume_other_links(self):
        self.fetch.side_effect = [
            self.response, FetchTimeoutError(), self.response,
        ]
        result = await self.check()
        self.assertEqual(
            result.sources, [self.sources[0], self.sources[2]]
        )
        self.assertEqual(self.fetch.await_count, 3)
        self.assertEqual(result.failures[0].stage, "fetch")
        self.assertEqual(result.error_code, "ai_timeout")

    async def test_policy_rejection_is_not_retried_and_later_link_runs(self):
        self.fetch.side_effect = [
            self.response, FetchPolicyError(), self.response,
        ]
        result = await self.check()
        self.assertEqual(
            result.sources, [self.sources[0], self.sources[2]]
        )
        self.assertFalse(result.unsafe_blocked)
        self.assertTrue(result.failures[0].policy_rejected)
        self.assertEqual(self.fetch.await_count, 3)
        self.assertEqual(self.feed.lookup.await_count, 2)
        self.assertIsNone(result.error_code)

    async def test_actual_fetcher_blocks_private_answer_and_checks_third_link(self):
        connect = AsyncMock(return_value=(object(), object()))
        resolve = AsyncMock(side_effect=[
            ("8.8.8.8",), ("127.0.0.1",), ("1.1.1.1",),
        ])
        exchange = AsyncMock(return_value=self.response)

        with patch(
            "rasid_ai.safe_fetcher.resolve_target", resolve
        ), patch(
            "rasid_ai.safe_fetcher.open_pinned_connection", connect
        ), patch(
            "rasid_ai.safe_fetcher.exchange_http", exchange
        ):
            result = await check_links(
                input_url=self.urls[0],
                extracted_links=self.urls[1:],
                feed_client=self.feed,
                contract=self.contract,
                fetch_policy=self.policy,
                timeout_seconds=5,
                feed_timeout_seconds=1,
                unsafe_link_status="Failed",
            )

        self.assertEqual(connect.await_count, 2)
        self.assertEqual(
            [c.args[1] for c in connect.await_args_list],
            ["8.8.8.8", "1.1.1.1"],
        )
        self.assertEqual(
            result.sources, [self.sources[0], self.sources[2]]
        )
        self.assertEqual(result.failures[0].position, 1)

    async def test_rate_limit_at_each_position_stops_later_calls(self):
        for failed in range(3):
            self.fetch.reset_mock()
            self.feed.reset_mock()

            async def feed(*, url_indicator):
                if self.urls.index(url_indicator) == failed:
                    raise ProviderRateLimited("12")
                return await self.valid_feed(url_indicator=url_indicator)

            self.feed.lookup.side_effect = feed
            with self.subTest(position=failed):
                with self.assertRaises(ServiceError) as caught:
                    await self.check()
                self.assertEqual(caught.exception.code, "rate_limited")
                self.assertEqual(caught.exception.retry_after, "12")
                self.assertEqual(self.fetch.await_count, failed + 1)
                self.assertEqual(self.feed.lookup.await_count, failed + 1)

    async def test_cancellation_from_fetch_or_feed_stops_later_calls(self):
        for stage in ("fetch", "feed"):
            self.fetch.reset_mock()
            self.feed.reset_mock()
            self.fetch.side_effect = None
            self.feed.lookup.side_effect = self.valid_feed

            if stage == "fetch":
                self.fetch.side_effect = [
                    self.response, asyncio.CancelledError(),
                ]
            else:
                async def cancelled(*, url_indicator):
                    if url_indicator == self.urls[1]:
                        raise asyncio.CancelledError()
                    return await self.valid_feed(
                        url_indicator=url_indicator
                    )

                self.feed.lookup.side_effect = cancelled

            with self.subTest(stage=stage):
                with self.assertRaises(asyncio.CancelledError):
                    await self.check()
                self.assertEqual(self.fetch.await_count, 2)

    async def test_total_deadline_preserves_prior_evidence_and_stops_third_link(self):
        async def fetch(url, *, policy):
            if url == self.urls[1]:
                await asyncio.Event().wait()
            return self.response

        self.fetch.side_effect = fetch
        result = await self.check(timeout_seconds=0.02)
        self.assertEqual(result.sources, [self.sources[0]])
        self.assertEqual(self.fetch.await_count, 2)
        self.assertEqual(result.error_code, "ai_timeout")
        self.assertEqual(result.failures[-1].stage, "agent")

    async def test_failure_metadata_contains_no_urls_or_body(self):
        self.fetch.side_effect = [
            self.response, FetchTransportError(), self.response,
        ]
        result = await self.check()
        failure = result.failures[0]
        self.assertEqual(
            set(vars(failure)),
            {"position", "stage", "error_code", "policy_rejected", "rejection_kind"},
        )
        visible = repr(result) + repr(failure) + repr(vars(failure))
        self.assertNotIn("https://", visible)
        self.assertNotIn("FICTIONAL_PRIVATE_BODY", visible)

    async def test_destination_only_summary_preserves_explicit_caller_label(self):
        self.fetch.side_effect = [
            self.response, FetchDestinationBlocked(), self.response,
        ]
        result = await self.check(unsafe_link_status="Skipped")
        self.assertEqual(result.status, "Skipped")
        self.assertEqual(
            result.sources, [self.sources[0], self.sources[2]]
        )
        self.assertTrue(result.unsafe_blocked)

    async def test_mixed_local_failures_retain_each_cause_in_selection_order(self):
        self.fetch.side_effect = [
            FetchDestinationBlocked(), self.response, FetchTransportError(),
        ]
        self.feed.lookup.side_effect = TimeoutError()
        result = await self.check()
        self.assertEqual(result.status, "Failed")
        self.assertEqual(
            [f.position for f in result.failures], [0, 1, 2]
        )
        self.assertEqual(
            [f.stage for f in result.failures],
            ["fetch", "feed", "fetch"],
        )
        self.assertEqual(
            [f.error_code for f in result.failures],
            [None, "ai_timeout", "ai_unavailable"],
        )
        self.assertEqual(result.error_code, "ai_timeout")
        self.assertTrue(result.unsafe_blocked)

    async def test_privacy_service_error_is_not_isolated_as_optional_failure(self):
        lookup = AsyncMock(
            side_effect=ServiceError("pii_scrub_failed")
        )
        with patch(
            "rasid_ai.link_checker.lookup_threat_sources", lookup
        ):
            with self.assertRaises(ServiceError) as caught:
                await self.check()
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.assertEqual(self.fetch.await_count, 1)

    async def test_expired_source_assembly_time_cannot_return_success(self):
        def slow_sources(*args, **kwargs):
            time.sleep(0.03)
            return build_sources(*args, **kwargs)

        with patch(
            "rasid_ai.link_checker.build_sources",
            side_effect=slow_sources,
        ):
            result = await self.check(
                extracted_links=[], timeout_seconds=0.01
            )
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_timeout")
        self.assertEqual(result.failures[-1].stage, "agent")


if __name__ == "__main__":
    unittest.main(verbosity=2)
