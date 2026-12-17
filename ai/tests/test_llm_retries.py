"""Exercise explicit retry policies with fictional provider failures."""

import asyncio
import unittest
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import (
    LlmClient, ProviderReply, ProviderUnavailable,
)
from rasid_ai.llm_retries import generate_with_retries
from rasid_ai.token_budget import ScanTokenBudget, TokenBudgetExceeded


class LlmRetryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = AsyncMock(spec=LlmClient)
        self.budget = ScanTokenBudget(100)

    async def generate(self, **overrides):
        arguments = dict(
            scrubber=lambda text: "fictional-cleaned",
            client=self.client,
            budget=self.budget,
            count_input_tokens=lambda text: 3,
            max_output_tokens=10,
            timeout_seconds=1,
            max_retries=1,
            retryable_codes=frozenset({"ai_unavailable"}),
        )
        arguments.update(overrides)
        return await generate_with_retries("fictional-input", **arguments)

    async def test_one_retry_can_succeed_and_both_attempts_are_charged(self):
        self.client.complete.side_effect = [
            ProviderUnavailable(),
            ProviderReply("Fictional answer", 3, 2),
        ]
        self.assertEqual(await self.generate(), "Fictional answer")
        self.assertEqual(self.client.complete.await_count, 2)
        self.assertEqual(self.budget.charged, 18)

    async def test_no_third_attempt(self):
        self.client.complete.side_effect = ProviderUnavailable()
        with self.assertRaises(ServiceError) as caught:
            await self.generate()
        self.assertEqual(caught.exception.code, "ai_unavailable")
        self.assertEqual(self.client.complete.await_count, 2)

    async def test_disabled_or_unselected_retry_is_not_attempted(self):
        for options in (
            {"max_retries": 0},
            {"retryable_codes": frozenset()},
        ):
            self.client.reset_mock()
            self.client.complete.side_effect = ProviderUnavailable()
            with self.subTest(options=options):
                with self.assertRaises(ServiceError):
                    await self.generate(**options)
                self.assertEqual(self.client.complete.await_count, 1)

    async def test_failed_scrub_is_never_retried(self):
        with self.assertRaises(ServiceError) as caught:
            await self.generate(scrubber=None)
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.complete.assert_not_called()

    async def test_shared_token_budget_can_block_retry(self):
        self.client.complete.side_effect = ProviderUnavailable()
        with self.assertRaises(TokenBudgetExceeded):
            await self.generate(budget=ScanTokenBudget(13))
        self.assertEqual(self.client.complete.await_count, 1)

    async def test_total_timeout_stops_provider_wait(self):
        async def blocked(**kwargs):
            await asyncio.Event().wait()

        self.client.complete.side_effect = blocked
        with self.assertRaises(ServiceError) as caught:
            await self.generate(timeout_seconds=0.02)
        self.assertEqual(caught.exception.code, "ai_timeout")
        self.assertEqual(self.client.complete.await_count, 1)

    async def test_invalid_policy_prevents_provider_call(self):
        for options in (
            {"max_retries": 2},
            {"max_retries": True},
            {"retryable_codes": frozenset({"internal_error"})},
            {"retryable_codes": frozenset({"rate_limited"})},
        ):
            with self.subTest(options=options):
                with self.assertRaises(ServiceError) as caught:
                    await self.generate(**options)
                self.assertEqual(caught.exception.code, "internal_error")
        self.client.complete.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
