"""Verify DNS validation without querying real nameservers."""

import asyncio
import socket
import unittest
from unittest.mock import AsyncMock, patch

from rasid_ai.fetch_addresses import FetchPolicyError
from rasid_ai.fetch_dns import resolve_target
from rasid_ai.fetch_url import parse_fetch_url


def answer(address, family=socket.AF_INET):
    sockaddr = (
        (address, 443, 0, 0)
        if family == socket.AF_INET6 else (address, 443)
    )
    return (
        family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", sockaddr
    )


class FetchDnsTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.target = parse_fetch_url(
            "https://example.com/", allowed_ports=frozenset({443})
        )

    async def test_all_address_families_are_requested_and_validated(self):
        lookup = AsyncMock(return_value=[
            answer("8.8.8.8"),
            answer("2606:4700:4700::1111", socket.AF_INET6),
        ])
        loop = asyncio.get_running_loop()
        with patch.object(loop, "getaddrinfo", lookup):
            addresses = await resolve_target(
                self.target, timeout_seconds=1
            )

        self.assertEqual(
            addresses, ("8.8.8.8", "2606:4700:4700::1111")
        )
        lookup.assert_awaited_once_with(
            "example.com", 443,
            family=socket.AF_UNSPEC,
            type=socket.SOCK_STREAM,
            proto=socket.IPPROTO_TCP,
        )

    async def test_one_private_answer_rejects_entire_resolution(self):
        loop = asyncio.get_running_loop()
        for records in (
            [answer("8.8.8.8"), answer("169.254.169.254")],
            [answer("8.8.8.8"), answer("::1", socket.AF_INET6)],
            [],
        ):
            with self.subTest(records=records):
                with patch.object(
                    loop, "getaddrinfo", AsyncMock(return_value=records)
                ):
                    with self.assertRaises(FetchPolicyError):
                        await resolve_target(self.target, timeout_seconds=1)

    async def test_lookup_failure_does_not_expose_error_content(self):
        loop = asyncio.get_running_loop()
        with patch.object(
            loop, "getaddrinfo",
            AsyncMock(side_effect=OSError("fictional-private-sentinel")),
        ):
            with self.assertRaises(FetchPolicyError) as caught:
                await resolve_target(self.target, timeout_seconds=1)
        self.assertEqual(
            str(caught.exception), "Fetch destination rejected."
        )
        self.assertTrue(caught.exception.__suppress_context__)

    async def test_timeout_stops_waiting(self):
        async def blocked_lookup(*args, **kwargs):
            await asyncio.Event().wait()

        with patch.object(
            asyncio.get_running_loop(), "getaddrinfo", blocked_lookup
        ):
            with self.assertRaises(FetchPolicyError):
                await resolve_target(self.target, timeout_seconds=0.01)

    async def test_cancellation_is_preserved(self):
        with patch.object(
            asyncio.get_running_loop(), "getaddrinfo",
            AsyncMock(side_effect=asyncio.CancelledError()),
        ):
            with self.assertRaises(asyncio.CancelledError):
                await resolve_target(self.target, timeout_seconds=1)

    async def test_invalid_timeout_prevents_lookup(self):
        lookup = AsyncMock()
        with patch.object(
            asyncio.get_running_loop(), "getaddrinfo", lookup
        ):
            for timeout in (0, -1, True, None, float("inf"), float("nan")):
                with self.subTest(timeout=timeout):
                    with self.assertRaises(FetchPolicyError):
                        await resolve_target(
                            self.target, timeout_seconds=timeout
                        )
        lookup.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
