"""Verify sequential orchestration and request-local failure handling."""

import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.orchestrator import AGENT_ORDER, run_agent_pipeline
from rasid_ai.token_budget import ScanTokenBudget


class OrchestratorTests(unittest.IsolatedAsyncioTestCase):
    async def pipeline(self, operations, **overrides):
        options = {
            "budget": ScanTokenBudget(100),
            "timeout_seconds": 5,
        }
        options.update(overrides)
        return await run_agent_pipeline(operations, **options)

    async def test_order_previous_results_and_shared_budget(self):
        calls = []
        budget = ScanTokenBudget(100)
        operations = {}

        for name in AGENT_ORDER:
            async def operation(
                *, previous, budget, timeout_seconds, name=name,
            ):
                self.assertEqual(tuple(previous), tuple(calls))
                self.assertIs(budget, shared_budget)
                self.assertGreater(timeout_seconds, 0)
                with self.assertRaises(TypeError):
                    previous["injected"] = None
                calls.append(name)
                return SimpleNamespace(status="Succeeded")

            operations[name] = operation

        shared_budget = budget
        result = await self.pipeline(operations, budget=budget)

        self.assertEqual(calls, list(AGENT_ORDER))
        self.assertEqual(
            result.agents,
            dict.fromkeys(AGENT_ORDER, "Succeeded"),
        )

    async def test_ordinary_failure_does_not_stop_later_stages(self):
        operations = {
            name: AsyncMock(
                return_value=SimpleNamespace(status="Succeeded")
            )
            for name in AGENT_ORDER
        }
        operations["messageAnalyzer"].side_effect = RuntimeError(
            "PRIVATE_SENTINEL"
        )

        result = await self.pipeline(operations)

        self.assertEqual(result.agents["messageAnalyzer"], "Failed")
        self.assertEqual(result.agents["verdictWriter"], "Succeeded")
        for operation in operations.values():
            operation.assert_awaited_once()
        self.assertNotIn("PRIVATE_SENTINEL", repr(result))

    async def test_all_missing_operations_are_skipped(self):
        result = await self.pipeline(dict.fromkeys(AGENT_ORDER))
        self.assertEqual(
            result.agents,
            dict.fromkeys(AGENT_ORDER, "Skipped"),
        )

    async def test_partial_result_reaches_next_stage(self):
        partial = SimpleNamespace(
            status="Failed",
            error_code="ai_unavailable",
            evidence=("fictional-evidence",),
        )

        async def inspect(*, previous, **kwargs):
            self.assertIs(previous["messageAnalyzer"].value, partial)
            return SimpleNamespace(status="Succeeded")

        operations = dict.fromkeys(AGENT_ORDER)
        operations["messageAnalyzer"] = AsyncMock(return_value=partial)
        operations["factResearcher"] = inspect

        result = await self.pipeline(operations)
        self.assertEqual(result.agents["factResearcher"], "Succeeded")

    async def test_privacy_failure_stops_later_stages(self):
        error = ServiceError("pii_scrub_failed")
        operations = {
            name: AsyncMock(
                return_value=SimpleNamespace(status="Succeeded")
            )
            for name in AGENT_ORDER
        }
        operations["messageAnalyzer"].side_effect = error

        with self.assertRaises(ServiceError) as caught:
            await self.pipeline(operations)

        self.assertIs(caught.exception, error)
        for name in AGENT_ORDER[1:]:
            operations[name].assert_not_called()

    async def test_deadline_cancels_stage_and_prevents_later_calls(self):
        cancelled = asyncio.Event()

        async def blocked(**kwargs):
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        operations = {
            name: AsyncMock(
                return_value=SimpleNamespace(status="Succeeded")
            )
            for name in AGENT_ORDER
        }
        operations["messageAnalyzer"] = blocked

        result = await self.pipeline(operations, timeout_seconds=0.05)

        self.assertTrue(cancelled.is_set())
        self.assertEqual(
            result.agents,
            dict.fromkeys(AGENT_ORDER, "Failed"),
        )
        for name in AGENT_ORDER[1:]:
            operations[name].assert_not_called()

    async def test_concurrent_requests_do_not_share_outcomes(self):
        async def run_request(marker):
            async def operation(*, previous, **kwargs):
                await asyncio.sleep(0)
                for outcome in previous.values():
                    self.assertEqual(outcome.value.marker, marker)
                return SimpleNamespace(
                    status="Succeeded", marker=marker
                )

            return await self.pipeline(
                dict.fromkeys(AGENT_ORDER, operation)
            )

        first, second = await asyncio.gather(
            run_request("first"), run_request("second")
        )

        self.assertIsNot(first, second)
        self.assertEqual(first.outcomes[0][1].value.marker, "first")
        self.assertEqual(second.outcomes[0][1].value.marker, "second")

    async def test_invalid_configuration_prevents_all_calls(self):
        operation = AsyncMock()
        valid = dict.fromkeys(AGENT_ORDER, operation)

        for operations, timeout in (
            ({}, 5),
            ({**valid, "extraAgent": operation}, 5),
            ({**valid, "linkChecker": 42}, 5),
            (valid, 0),
            (valid, True),
        ):
            with self.subTest(timeout=timeout):
                with self.assertRaises(ServiceError):
                    await self.pipeline(
                        operations, timeout_seconds=timeout
                    )

        operation.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
