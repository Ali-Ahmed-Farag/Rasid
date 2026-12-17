"""Verify DNS failures retain transport/timeout classification."""

import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from rasid_ai.fetch_addresses import FetchTransportError, FetchTimeoutError
from rasid_ai.fetch_dns import resolve_target
from rasid_ai.fetch_url import parse_fetch_url


class FetchDnsErrorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.target = parse_fetch_url(
            "https://example.org/", allowed_ports=frozenset({443})
        )

    async def test_lookup_error_is_transport_failure(self):
        with patch.object(
            asyncio.get_running_loop(), "getaddrinfo",
            AsyncMock(side_effect=OSError("fictional-private-sentinel")),
        ):
            with self.assertRaises(FetchTransportError) as caught:
                await resolve_target(self.target, timeout_seconds=1)
        self.assertNotIsInstance(caught.exception, FetchTimeoutError)
        self.assertNotIn("fictional-private-sentinel", str(caught.exception))

    async def test_lookup_deadline_is_timeout_failure(self):
        async def blocked(*args, **kwargs):
            await asyncio.Event().wait()

        with patch.object(
            asyncio.get_running_loop(), "getaddrinfo", blocked
        ):
            with self.assertRaises(FetchTimeoutError):
                await resolve_target(self.target, timeout_seconds=0.01)


if __name__ == "__main__":
    unittest.main(verbosity=2)
