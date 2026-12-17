"""Verify gated single-attempt calls without contacting a provider."""

import asyncio
import time
import unittest
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import (
    LlmClient,
    ProviderRateLimited,
    ProviderReply,
    ProviderUnavailable,
    generate_text,
)
from rasid_ai.token_budget import ScanTokenBudget, TokenBudgetExceeded


class LlmAdapterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = AsyncMock(spec=LlmClient)
        self.client.complete.return_value = ProviderReply(
            "Fictional answer", 3, 2
        )
        self.scrubber = Mock(return_value="fictional-cleaned")
        self.counter = Mock(return_value=3)
        self.budget = ScanTokenBudget(100)

    async def generate(self, **overrides):
        arguments = dict(
            scrubber=self.scrubber,
            client=self.client,
            budget=self.budget,
            count_input_tokens=self.counter,
            max_output_tokens=10,
            timeout_seconds=1,
        )
        arguments.update(overrides)
        return await generate_text(
            "fictional-private-input", **arguments
        )

    async def test_only_scrubbed_text_reaches_counter_and_client(self):
        self.assertEqual(await self.generate(), "Fictional answer")
        self.counter.assert_called_once_with("fictional-cleaned")
        self.client.complete.assert_awaited_once_with(
            text="fictional-cleaned", max_output_tokens=10
        )
        self.assertEqual(self.budget.charged, 5)

    async def test_missing_or_failing_scrubber_prevents_provider_call(self):
        for scrubber in (
            None, Mock(side_effect=RuntimeError("fictional-private-sentinel"))
        ):
            with self.subTest(scrubber_missing=scrubber is None):
                with self.assertRaises(ServiceError) as caught:
                    await self.generate(scrubber=scrubber)
                self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.counter.assert_not_called()
        self.client.complete.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_provider_failure_mapping_and_unknown_usage_charge(self):
        for failure, code in (
            (ProviderUnavailable("fictional-sentinel"), "ai_unavailable"),
            (OSError("fictional-sentinel"), "ai_unavailable"),
            (ProviderRateLimited("fictional-sentinel"), "rate_limited"),
            (TimeoutError("fictional-sentinel"), "ai_timeout"),
        ):
            with self.subTest(code=code):
                budget = ScanTokenBudget(100)
                self.client.complete.side_effect = failure
                with self.assertRaises(ServiceError) as caught:
                    await self.generate(budget=budget)
                self.assertEqual(caught.exception.code, code)
                self.assertEqual(str(caught.exception), code)
                self.assertEqual(budget.charged, 13)

    async def test_invalid_output_maps_to_internal_error(self):
        self.client.complete.return_value = ProviderReply("", 3, 2)
        with self.assertRaises(ServiceError) as caught:
            await self.generate()
        self.assertEqual(caught.exception.code, "internal_error")
        self.assertEqual(self.budget.charged, 5)

    async def test_timeout_cancels_wait_and_keeps_reservation(self):
        async def blocked(**kwargs):
            await asyncio.Event().wait()

        self.client.complete.side_effect = blocked
        with self.assertRaises(ServiceError) as caught:
            await self.generate(timeout_seconds=0.01)
        self.assertEqual(caught.exception.code, "ai_timeout")
        self.assertEqual(self.budget.charged, 13)

    async def test_cancellation_is_preserved_and_charged(self):
        self.client.complete.side_effect = asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await self.generate()
        self.assertEqual(self.budget.charged, 13)

    async def test_reply_representation_hides_text(self):
        reply = ProviderReply("fictional-private-sentinel", 3, 2)
        self.assertEqual(repr(reply), "<ProviderReply content redacted>")


    async def test_invalid_token_counter_prevents_call(self):
        with self.assertRaises(ServiceError) as caught:
            await self.generate(count_input_tokens=lambda text: True)
        self.assertEqual(caught.exception.code, "internal_error")
        self.client.complete.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_exhausted_budget_prevents_call(self):
        with self.assertRaises(TokenBudgetExceeded):
            await self.generate(budget=ScanTokenBudget(12))
        self.client.complete.assert_not_called()

    async def test_malformed_provider_reply_keeps_reservation(self):
        self.client.complete.return_value = {
            "fictional-private-sentinel": "invalid"
        }
        with self.assertRaises(ServiceError) as caught:
            await self.generate()
        self.assertEqual(str(caught.exception), "internal_error")
        self.assertEqual(self.budget.charged, 13)

    async def test_output_limit_violation_is_charged_and_rejected(self):
        self.client.complete.return_value = ProviderReply(
            "Fictional excessive output", 3, 11
        )
        with self.assertRaises(ServiceError) as caught:
            await self.generate()
        self.assertEqual(caught.exception.code, "internal_error")
        self.assertEqual(self.budget.charged, 14)

    async def test_invalid_reported_usage_keeps_full_reservation(self):
        self.client.complete.return_value = ProviderReply(
            "Fictional answer", -1, 2
        )
        with self.assertRaises(ServiceError):
            await self.generate()
        self.assertEqual(self.budget.charged, 13)


    async def test_expired_counter_time_prevents_call(self):
        def slow_counter(text):
            # Simulate synchronous work exceeding the supplied test deadline.
            time.sleep(0.02)
            return 3

        with self.assertRaises(ServiceError) as caught:
            await self.generate(
                count_input_tokens=slow_counter,
                timeout_seconds=0.005,
            )
        self.assertEqual(caught.exception.code, "ai_timeout")
        self.client.complete.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_expired_scrub_time_prevents_call(self):
        def slow_scrubber(text):
            time.sleep(0.02)
            return "fictional-cleaned"

        with self.assertRaises(ServiceError) as caught:
            await self.generate(
                scrubber=slow_scrubber,
                timeout_seconds=0.005,
            )
        self.assertEqual(caught.exception.code, "ai_timeout")
        self.client.complete.assert_not_called()
        self.assertEqual(self.budget.charged, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
