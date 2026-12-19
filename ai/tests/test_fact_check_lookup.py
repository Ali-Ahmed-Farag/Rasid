"""Verify privacy cutoff, bounded waiting and untrusted response handling."""

import asyncio
import time
import unittest
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.fact_check import FactCheckClient, FactCheckReply
from rasid_ai.fact_check_lookup import lookup_fact_check


class FactCheckLookupTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = AsyncMock(spec=FactCheckClient)
        self.client.lookup_claim.return_value = FactCheckReply("fictional")

    async def lookup(self, **overrides):
        options = dict(
            scrubber=lambda text: "Fictional scrubbed claim",
            client=self.client,
            timeout_seconds=1,
            max_response_chars=100,
        )
        options.update(overrides)
        return await lookup_fact_check("FICTIONAL_PRIVATE_CLAIM", **options)

    async def test_only_scrubbed_claim_reaches_client(self):
        reply = await self.lookup()
        self.assertEqual(reply.text, "fictional")
        self.client.lookup_claim.assert_awaited_once_with(
            claim="Fictional scrubbed claim"
        )

    async def test_missing_failed_invalid_or_empty_scrub_stops_client(self):
        def failing(text):
            raise ValueError("FICTIONAL_PRIVATE_ERROR")

        for scrubber in (None, failing, lambda text: None, lambda text: " "):
            with self.subTest(missing=scrubber is None):
                with self.assertRaises(ServiceError) as caught:
                    await self.lookup(scrubber=scrubber)
                self.assertEqual(caught.exception.code, "pii_scrub_failed")
                self.assertNotIn("FICTIONAL_PRIVATE", str(caught.exception))
        self.client.lookup_claim.assert_not_called()

    async def test_invalid_policy_stops_client(self):
        for override in (
            {"timeout_seconds": 0},
            {"timeout_seconds": True},
            {"timeout_seconds": float("nan")},
            {"max_response_chars": 0},
            {"max_response_chars": True},
        ):
            with self.subTest(override=override):
                with self.assertRaises(ServiceError):
                    await self.lookup(**override)
        self.client.lookup_claim.assert_not_called()

    async def test_scrub_elapsed_time_prevents_late_call(self):
        def slow(text):
            time.sleep(0.02)
            return "Fictional scrubbed claim"

        with self.assertRaises(ServiceError) as caught:
            await self.lookup(scrubber=slow, timeout_seconds=0.005)
        self.assertEqual(caught.exception.code, "ai_timeout")
        self.client.lookup_claim.assert_not_called()

    async def test_timeout_cancels_provider_wait(self):
        cancelled = asyncio.Event()

        async def blocked(**kwargs):
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        self.client.lookup_claim.side_effect = blocked
        with self.assertRaises(ServiceError) as caught:
            await self.lookup(timeout_seconds=0.01)
        self.assertEqual(caught.exception.code, "ai_timeout")
        self.assertTrue(cancelled.is_set())
        self.assertEqual(self.client.lookup_claim.await_count, 1)

    async def test_cancellation_and_service_error_are_preserved(self):
        self.client.lookup_claim.side_effect = asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await self.lookup()

        error = ServiceError("rate_limited")
        error.retry_after = "12"
        self.client.lookup_claim.side_effect = error
        with self.assertRaises(ServiceError) as caught:
            await self.lookup()
        self.assertIs(caught.exception, error)
        self.assertEqual(caught.exception.retry_after, "12")

    async def test_malformed_or_oversized_reply_is_rejected(self):
        for reply in (None, {}, FactCheckReply(None), FactCheckReply("x" * 101)):
            self.client.lookup_claim.return_value = reply
            with self.subTest(kind=type(reply).__name__):
                with self.assertRaises(ServiceError) as caught:
                    await self.lookup()
                self.assertEqual(caught.exception.code, "internal_error")

        self.client.lookup_claim.return_value = FactCheckReply("x" * 100)
        self.assertEqual(len((await self.lookup()).text), 100)

    async def test_unexpected_provider_failure_is_sanitized(self):
        self.client.lookup_claim.side_effect = RuntimeError(
            "FICTIONAL_PRIVATE_PROVIDER"
        )
        with self.assertRaises(ServiceError) as caught:
            await self.lookup()
        self.assertEqual(caught.exception.code, "ai_unavailable")
        self.assertIsNone(caught.exception.__context__)
        self.assertEqual(self.client.lookup_claim.await_count, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
