"""Verify complete fetch policy using offline dependency substitutes."""

import asyncio
import unittest
from dataclasses import replace
from unittest.mock import AsyncMock, patch

from rasid_ai.fetch_addresses import FetchPolicyError
from rasid_ai.fetch_http import FetchResponse
from rasid_ai.safe_fetcher import FetchPolicy, fetch_url


class SafeFetcherTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.policy = FetchPolicy(
            allowed_ports=frozenset({80, 443}),
            allowed_media_types=frozenset({"text/plain"}),
            dns_timeout_seconds=1,
            connect_timeout_seconds=1,
            exchange_timeout_seconds=1,
            total_timeout_seconds=5,
            max_header_bytes=1024,
            max_body_bytes=32,
        )
        self.resolve = AsyncMock(return_value=("8.8.8.8",))
        self.connect = AsyncMock(return_value=(object(), object()))
        self.exchange = AsyncMock(return_value=self.success())
        for name, replacement in (
            ("resolve_target", self.resolve),
            ("open_pinned_connection", self.connect),
            ("exchange_http", self.exchange),
        ):
            patcher = patch("rasid_ai.safe_fetcher." + name, replacement)
            patcher.start()
            self.addCleanup(patcher.stop)

    def success(self):
        return FetchResponse(200, ((b"content-type", b"text/plain"),), b"ok")

    def redirect(self, location=b"/next"):
        return FetchResponse(302, ((b"location", location),), b"")

    async def test_success_connects_only_to_approved_ip(self):
        result = await fetch_url(
            "https://example.com/", policy=self.policy
        )
        self.assertEqual(result.body, b"ok")
        self.assertEqual(self.connect.await_args.args[1], "8.8.8.8")

    async def test_redirect_revalidates_and_resolves_new_host(self):
        self.exchange.side_effect = [
            self.redirect(b"https://other.example/next"), self.success()
        ]
        await fetch_url("https://example.com/", policy=self.policy)
        self.assertEqual(self.resolve.await_count, 2)
        self.assertEqual(
            self.resolve.await_args_list[1].args[0].host, "other.example"
        )

    async def test_private_redirect_is_rejected_before_second_dns(self):
        self.exchange.return_value = self.redirect(b"http://127.0.0.1/")
        with self.assertRaises(FetchPolicyError):
            await fetch_url("https://example.com/", policy=self.policy)
        self.assertEqual(self.resolve.await_count, 1)
        self.assertEqual(self.connect.await_count, 1)

    async def test_changed_dns_answer_blocks_second_connection(self):
        self.resolve.side_effect = [
            ("8.8.8.8",), ("8.8.8.8", "169.254.169.254")
        ]
        self.exchange.return_value = self.redirect()
        with self.assertRaises(FetchPolicyError):
            await fetch_url("https://example.com/", policy=self.policy)
        self.assertEqual(self.connect.await_count, 1)

    async def test_three_redirects_are_allowed(self):
        self.exchange.side_effect = [
            self.redirect(b"/one"), self.redirect(b"/two"),
            self.redirect(b"/three"), self.success(),
        ]
        result = await fetch_url("https://example.com/", policy=self.policy)
        self.assertEqual(result.status, 200)
        self.assertEqual(result.redirect_count, 3)
        self.assertEqual(self.connect.await_count, 4)

    async def test_fourth_redirect_is_not_followed(self):
        self.exchange.return_value = self.redirect()
        with self.assertRaises(FetchPolicyError):
            await fetch_url("https://example.com/", policy=self.policy)
        self.assertEqual(self.connect.await_count, 4)

    async def test_invalid_locations_are_rejected(self):
        for headers in (
            (), ((b"location", b""),),
            ((b"location", b"/a"), (b"location", b"/b")),
            ((b"location", b" http://example.com/"),),
            ((b"location", b"file:///fictional"),),
        ):
            with self.subTest(headers=headers):
                self.exchange.return_value = FetchResponse(302, headers, b"")
                with self.assertRaises(FetchPolicyError):
                    await fetch_url(
                        "https://example.com/", policy=self.policy
                    )


    async def test_total_deadline_stops_dns_wait(self):
        async def blocked_resolution(*args, **kwargs):
            await asyncio.Event().wait()

        self.resolve.side_effect = blocked_resolution
        policy = replace(self.policy, total_timeout_seconds=0.05)

        with self.assertRaises(FetchPolicyError):
            await fetch_url("https://example.com/", policy=policy)

        self.connect.assert_not_called()
        self.exchange.assert_not_called()

    async def test_cancellation_is_not_converted_to_policy_error(self):
        self.resolve.side_effect = asyncio.CancelledError()

        with self.assertRaises(asyncio.CancelledError):
            await fetch_url(
                "https://example.com/", policy=self.policy
            )

        self.connect.assert_not_called()
        self.exchange.assert_not_called()

    async def test_invalid_initial_url_never_reaches_dns(self):
        with self.assertRaises(FetchPolicyError):
            await fetch_url(
                "http://169.254.169.254/", policy=self.policy
            )

        self.resolve.assert_not_called()
        self.connect.assert_not_called()
        self.exchange.assert_not_called()

    async def test_connection_failure_is_not_retried_or_exposed(self):
        self.connect.side_effect = OSError(
            "fictional-private-connection-sentinel"
        )

        with self.assertRaises(FetchPolicyError) as caught:
            await fetch_url(
                "https://example.com/", policy=self.policy
            )

        self.assertEqual(
            str(caught.exception), "Fetch destination rejected."
        )
        self.connect.assert_awaited_once()
        self.exchange.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
