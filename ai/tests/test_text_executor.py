"""Verify request-local execution resources and failure handling."""

import asyncio
import unittest
from unittest.mock import AsyncMock, Mock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.text_executor import execute_text_analysis
from rasid_ai.token_budget import (
    ScanTokenBudget,
    TokenBudgetExceeded,
)


class TextExecutorTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.contract = Mock()
        self.adapters = {
            "message_agent": AsyncMock(),
            "link_agent": AsyncMock(),
            "research_agent": AsyncMock(),
            "writer_agent": AsyncMock(),
        }

    async def execute(self, content="Synthetic text"):
        return await execute_text_analysis(
            content,
            contract=self.contract,
            token_limit=6000,
            **self.adapters,
        )

    async def test_pipeline_arguments(self):
        with (
            patch(
                "rasid_ai.text_executor.run_text_pipeline",
                new_callable=AsyncMock,
            ) as pipeline,
            patch(
                "rasid_ai.text_executor.extract_pipeline_response",
            ) as extract,
        ):
            extract.return_value = {"synthetic": True}

            result = await self.execute("Hello مرحبا")

            self.assertEqual(result, {"synthetic": True})
            args, kwargs = pipeline.call_args
            self.assertEqual(args, ("Hello مرحبا",))
            self.assertIs(kwargs["contract"], self.contract)
            self.assertEqual(kwargs["timeout_seconds"], 20)
            self.assertIsInstance(kwargs["budget"], ScanTokenBudget)
            self.assertEqual(kwargs["budget"].remaining, 6000)

            for name, adapter in self.adapters.items():
                self.assertIs(kwargs[name], adapter)

            extract.assert_called_once_with(
                pipeline.return_value,
                contract=self.contract,
                input_type="text",
            )

    async def test_request_budgets_are_independent(self):
        with (
            patch(
                "rasid_ai.text_executor.run_text_pipeline",
                new_callable=AsyncMock,
            ) as pipeline,
            patch(
                "rasid_ai.text_executor.extract_pipeline_response",
            ),
        ):
            await self.execute("First synthetic request")
            await self.execute("Second synthetic request")

            first = pipeline.call_args_list[0].kwargs["budget"]
            second = pipeline.call_args_list[1].kwargs["budget"]

            self.assertIsNot(first, second)
            first.reserve(100)

            self.assertEqual(first.remaining, 5900)
            self.assertEqual(second.remaining, 6000)

    async def test_budget_exhaustion(self):
        with patch(
            "rasid_ai.text_executor.run_text_pipeline",
            side_effect=TokenBudgetExceeded(),
        ):
            with self.assertRaises(ServiceError) as caught:
                await self.execute()

        self.assertEqual(caught.exception.code, "internal_error")

    async def test_timeout(self):
        async def slow_pipeline(*args, **kwargs):
            await asyncio.sleep(1)

        with (
            patch(
                "rasid_ai.text_executor.TEXT_TIMEOUT_SECONDS",
                0.01,
            ),
            patch(
                "rasid_ai.text_executor.run_text_pipeline",
                side_effect=slow_pipeline,
            ),
        ):
            with self.assertRaises(ServiceError) as caught:
                await self.execute()

        self.assertEqual(caught.exception.code, "ai_timeout")

    async def test_privacy_failure_propagates(self):
        with patch(
            "rasid_ai.text_executor.run_text_pipeline",
            side_effect=ServiceError("pii_scrub_failed"),
        ):
            with self.assertRaises(ServiceError) as caught:
                await self.execute()

        self.assertEqual(caught.exception.code, "pii_scrub_failed")

    async def test_cancellation_propagates(self):
        with patch(
            "rasid_ai.text_executor.run_text_pipeline",
            side_effect=asyncio.CancelledError(),
        ):
            with self.assertRaises(asyncio.CancelledError):
                await self.execute()


if __name__ == "__main__":
    unittest.main(verbosity=2)
