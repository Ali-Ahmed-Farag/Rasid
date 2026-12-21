"""Verify agent isolation, request deadlines and shared token accounting."""

import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from rasid_ai.agent_runner import run_agent
from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.token_budget import ScanTokenBudget, TokenBudgetExceeded


class AgentRunnerTests(unittest.IsolatedAsyncioTestCase):
    async def run_operation(self, operation, **overrides):
        options = {
            "budget": ScanTokenBudget(100),
            "deadline": asyncio.get_running_loop().time() + 5,
        }
        options.update(overrides)
        return await run_agent(operation, **options)

    async def test_success_receives_same_budget_and_remaining_time(self):
        budget = ScanTokenBudget(100)
        value = SimpleNamespace(status="Succeeded", error_code=None)
        operation = AsyncMock(return_value=value)

        result = await self.run_operation(operation, budget=budget)

        self.assertEqual(result.status, "Succeeded")
        self.assertIs(result.value, value)
        self.assertIs(operation.call_args.kwargs["budget"], budget)
        remaining = operation.call_args.kwargs["timeout_seconds"]
        self.assertGreater(remaining, 0)
        self.assertLessEqual(remaining, 5)

    async def test_missing_operation_is_skipped(self):
        result = await self.run_operation(None)
        self.assertEqual(result.status, "Skipped")
        self.assertIsNone(result.value)

    async def test_failed_component_preserves_partial_result(self):
        value = SimpleNamespace(
            status="Failed",
            error_code="ai_unavailable",
            evidence=("fictional-retained-evidence",),
        )
        result = await self.run_operation(AsyncMock(return_value=value))

        self.assertEqual(result.status, "Failed")
        self.assertIs(result.value, value)
        self.assertEqual(result.error_code, "ai_unavailable")

    async def test_ordinary_failure_allows_later_operation(self):
        first = await self.run_operation(
            AsyncMock(side_effect=RuntimeError("PRIVATE_SENTINEL"))
        )
        second = await self.run_operation(
            AsyncMock(return_value=SimpleNamespace(status="Succeeded"))
        )

        self.assertEqual(first.status, "Failed")
        self.assertEqual(first.error_code, "internal_error")
        self.assertIsNone(first.value)
        self.assertNotIn("PRIVATE_SENTINEL", repr(first))
        self.assertEqual(second.status, "Succeeded")

    async def test_service_failure_is_isolated(self):
        result = await self.run_operation(
            AsyncMock(side_effect=ServiceError("ai_unavailable"))
        )
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_unavailable")

    async def test_fatal_errors_preserve_identity_and_retry_guidance(self):
        rate_limit = ServiceError("rate_limited")
        rate_limit.retry_after = "12"
        errors = (
            ServiceError("pii_scrub_failed"),
            rate_limit,
            InvalidModelOutput(),
            asyncio.CancelledError(),
        )
        for error in errors:
            with self.subTest(kind=type(error).__name__):
                with self.assertRaises(type(error)) as caught:
                    await self.run_operation(AsyncMock(side_effect=error))
                self.assertIs(caught.exception, error)

        self.assertEqual(rate_limit.retry_after, "12")

    async def test_expired_deadline_prevents_operation(self):
        operation = AsyncMock()
        result = await self.run_operation(operation, deadline=0)

        self.assertEqual(result.error_code, "ai_timeout")
        operation.assert_not_called()

    async def test_timeout_cancels_running_operation(self):
        cancelled = asyncio.Event()

        async def blocked(**kwargs):
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        result = await self.run_operation(
            blocked,
            deadline=asyncio.get_running_loop().time() + 0.05,
        )

        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_timeout")
        self.assertTrue(cancelled.is_set())

    async def test_budget_is_shared_and_exhaustion_propagates(self):
        budget = ScanTokenBudget(10)

        async def consume(*, budget, timeout_seconds):
            ticket = budget.reserve(6)
            budget.settle(ticket, used_tokens=6)
            return SimpleNamespace(status="Succeeded")

        first = await self.run_operation(consume, budget=budget)
        self.assertEqual(first.status, "Succeeded")
        self.assertEqual(budget.charged, 6)

        with self.assertRaises(TokenBudgetExceeded):
            await self.run_operation(consume, budget=budget)

        self.assertEqual(budget.charged, 6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
