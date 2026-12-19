"""Verify rejection categories using offline streams and transports."""

import asyncio
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from rasid_ai.fetch_addresses import (
    FetchDestinationBlocked, FetchPolicyError, FetchResponseRejected,
    FetchTimeoutError, FetchTransportError, FetchURLRejected, public_address,
)
from rasid_ai.fetch_connection import verify_peer
from rasid_ai.fetch_http import FetchResponse, exchange_http
from rasid_ai.fetch_url import parse_fetch_url
from rasid_ai.link_checker import check_links
from rasid_ai.response_contract import ResponseContract
from rasid_ai.safe_fetcher import FetchPolicy, fetch_url
from rasid_ai.threat_feed import ThreatFeedClient

ROOT = Path(__file__).resolve().parents[1]


def policy():
    return FetchPolicy(
        allowed_ports=frozenset({80, 443}),
        allowed_media_types=frozenset({"text/plain"}),
        dns_timeout_seconds=1,
        connect_timeout_seconds=1,
        exchange_timeout_seconds=1,
        total_timeout_seconds=2,
        max_header_bytes=1024,
        max_body_bytes=64,
    )


class DestinationRejectionTests(unittest.TestCase):
    def test_nonpublic_addresses_forbidden_hosts_and_ports_are_destination_blocks(self):
        for address in ("127.0.0.1", "10.0.0.1", "::1", "fe80::1%eth0"):
            with self.subTest(address=address):
                with self.assertRaises(FetchDestinationBlocked):
                    public_address(address)

        for url in (
            "http://localhost/",
            "http://metadata.google.internal/",
            "https://example.org:8443/",
        ):
            with self.subTest(url=url):
                with self.assertRaises(FetchDestinationBlocked):
                    parse_fetch_url(
                        url, allowed_ports=frozenset({80, 443})
                    )

    def test_unsupported_url_forms_are_not_destination_blocks(self):
        for url in (
            "file:///fictional",
            "https://user:FICTIONAL_PRIVATE@example.org/",
            "https://exa mple.org/",
            "https://example.org:bad/",
        ):
            with self.subTest(url=url):
                with self.assertRaises(FetchURLRejected) as caught:
                    parse_fetch_url(
                        url, allowed_ports=frozenset({80, 443})
                    )
                self.assertNotIsInstance(
                    caught.exception, FetchDestinationBlocked
                )
                self.assertNotIn(
                    "FICTIONAL_PRIVATE", str(caught.exception)
                )

    def test_peer_mismatch_or_missing_peer_is_a_destination_block(self):
        for peer in (
            None, (), ("127.0.0.1", 443), ("1.1.1.1", 443),
        ):
            with self.subTest(peer=peer):
                with self.assertRaises(FetchDestinationBlocked):
                    verify_peer(peer, "8.8.8.8")


class HttpRejectionTests(unittest.IsolatedAsyncioTestCase):
    async def exchange(self, payload, *, write_error=None, **overrides):
        reader = asyncio.StreamReader()
        if payload is not None:
            reader.feed_data(payload)
            reader.feed_eof()

        self.writer = Mock()
        self.writer.drain = AsyncMock(side_effect=write_error)
        options = dict(
            max_header_bytes=1024,
            max_body_bytes=64,
            timeout_seconds=0.02,
            allowed_media_types=frozenset({"text/plain"}),
        )
        options.update(overrides)
        target = parse_fetch_url(
            "https://example.org/", allowed_ports=frozenset({443})
        )
        return await exchange_http(
            reader, self.writer, target, **options
        )

    async def test_format_limits_media_and_encoding_are_response_rejections(self):
        payloads = (
            b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\n\r\n",
            b"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\n"
            b"Content-Length: 0\r\n\r\n",
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Content-Encoding: gzip\r\nContent-Length: 0\r\n\r\n",
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Content-Length: 65\r\n\r\n",
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Transfer-Encoding: chunked\r\n\r\n41\r\n"
            + b"x" * 65 + b"\r\n0\r\n\r\n",
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Content-Length: 5\r\n\r\nhi",
            b"HTTP/1.1 200 OK\r\nX-Large: "
            + b"x" * 1100 + b"\r\n\r\n",
            b"HTTP/1.1 200 OK\r\nContent-Type: text/\xff\r\n"
            b"Content-Length: 0\r\n\r\n",
        )
        for index, payload in enumerate(payloads):
            with self.subTest(case=index):
                with self.assertRaises(FetchResponseRejected) as caught:
                    await self.exchange(payload)
                self.assertNotIsInstance(
                    caught.exception, FetchDestinationBlocked
                )
                self.assertNotIsInstance(
                    caught.exception, FetchTransportError
                )
                self.writer.close.assert_called_once()

    async def test_invalid_limits_remain_configuration_policy_errors(self):
        with self.assertRaises(FetchPolicyError) as caught:
            await self.exchange(b"", max_body_bytes=0)
        self.assertIs(type(caught.exception), FetchPolicyError)
        self.writer.close.assert_called_once()

    async def test_transport_failure_and_timeout_keep_their_distinct_types(self):
        with self.assertRaises(FetchTransportError) as caught:
            await self.exchange(
                None, write_error=OSError("FICTIONAL_PRIVATE")
            )
        self.assertNotIsInstance(
            caught.exception, FetchResponseRejected
        )
        self.assertNotIn("FICTIONAL_PRIVATE", str(caught.exception))
        self.writer.close.assert_called_once()

        with self.assertRaises(FetchTimeoutError):
            await self.exchange(None)
        self.writer.close.assert_called_once()


class FetchRejectionIntegrationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.feed = AsyncMock(spec=ThreatFeedClient)
        self.source = {
            "type": "ThreatFeed",
            "title": "Fictional source",
            "url": "https://feed.example/public-source",
        }
        self.feed.lookup.return_value = [self.source]

    async def check(self, **overrides):
        options = dict(
            input_url="https://example.org/path",
            extracted_links=[],
            feed_client=self.feed,
            contract=self.contract,
            fetch_policy=policy(),
            timeout_seconds=2,
            feed_timeout_seconds=1,
            unsafe_link_status="Skipped",
        )
        options.update(overrides)
        return await check_links(**options)

    async def test_redirect_rejections_distinguish_blocked_target_from_bad_response(self):
        for location, expected in (
            (b"http://127.0.0.1/", FetchDestinationBlocked),
            (b"file:///fictional", FetchResponseRejected),
            (b"\xff", FetchResponseRejected),
            (b" /bad", FetchResponseRejected),
        ):
            with self.subTest(location=location):
                resolve = AsyncMock(return_value=("8.8.8.8",))
                connect = AsyncMock(
                    return_value=(object(), object())
                )
                exchange = AsyncMock(return_value=FetchResponse(
                    302, ((b"location", location),), b""
                ))
                with patch(
                    "rasid_ai.safe_fetcher.resolve_target", resolve
                ), patch(
                    "rasid_ai.safe_fetcher.open_pinned_connection", connect
                ), patch(
                    "rasid_ai.safe_fetcher.exchange_http", exchange
                ):
                    with self.assertRaises(expected):
                        await fetch_url(
                            "https://example.org/", policy=policy()
                        )
                self.assertEqual(connect.await_count, 1)

        with patch(
            "rasid_ai.safe_fetcher.resolve_target",
            AsyncMock(return_value=("8.8.8.8",)),
        ), patch(
            "rasid_ai.safe_fetcher.open_pinned_connection",
            AsyncMock(return_value=(object(), object())),
        ), patch(
            "rasid_ai.safe_fetcher.exchange_http",
            AsyncMock(return_value=FetchResponse(
                302, ((b"location", b"/next"),), b""
            )),
        ) as exchange:
            with self.assertRaises(FetchResponseRejected):
                await fetch_url(
                    "https://example.org/", policy=policy()
                )
        self.assertEqual(exchange.await_count, 4)

    async def test_only_destination_rejection_sets_unsafe_flag_and_uses_caller_label(self):
        for error, kind in (
            (FetchDestinationBlocked(), "destination"),
            (FetchResponseRejected(), "response"),
            (FetchURLRejected(), "url"),
            (FetchPolicyError(), "policy"),
        ):
            self.feed.reset_mock()
            with self.subTest(kind=kind):
                with patch(
                    "rasid_ai.link_checker.fetch_url",
                    AsyncMock(side_effect=error),
                ):
                    result = await self.check()

                self.assertEqual(
                    result.unsafe_blocked, kind == "destination"
                )
                self.assertEqual(
                    result.status,
                    "Skipped" if kind == "destination" else "Failed",
                )
                self.assertEqual(
                    result.failures[0].rejection_kind, kind
                )
                self.assertTrue(result.failures[0].policy_rejected)
                self.assertIsNone(result.error_code)
                self.feed.lookup.assert_not_called()

    async def test_response_rejection_keeps_later_link_without_false_destination_flag(self):
        fetch = AsyncMock(side_effect=[
            FetchResponseRejected(),
            FetchResponse(200, (), b"fictional"),
        ])
        with patch("rasid_ai.link_checker.fetch_url", fetch):
            result = await self.check(
                extracted_links=["https://other.example/path"]
            )

        self.assertEqual(fetch.await_count, 2)
        self.feed.lookup.assert_awaited_once()
        self.assertEqual(result.sources, [self.source])
        self.assertEqual(result.status, "Failed")
        self.assertFalse(result.unsafe_blocked)
        self.assertEqual(
            result.failures[0].rejection_kind, "response"
        )

    async def test_actual_http_parser_preserves_response_rejection_through_agent(self):
        reader = asyncio.StreamReader()
        reader.feed_data(
            b"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\n"
            b"Content-Length: 0\r\n\r\n"
        )
        reader.feed_eof()
        writer = Mock()
        writer.drain = AsyncMock()

        with patch(
            "rasid_ai.safe_fetcher.resolve_target",
            AsyncMock(return_value=("8.8.8.8",)),
        ), patch(
            "rasid_ai.safe_fetcher.open_pinned_connection",
            AsyncMock(return_value=(reader, writer)),
        ):
            result = await self.check()

        self.assertEqual(result.status, "Failed")
        self.assertFalse(result.unsafe_blocked)
        self.assertEqual(
            result.failures[0].rejection_kind, "response"
        )
        self.feed.lookup.assert_not_called()
        writer.close.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
