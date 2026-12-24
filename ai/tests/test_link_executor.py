"""Verify URL analysis execution and request-local resources."""

import asyncio
import unittest
from unittest.mock import AsyncMock, Mock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.link_executor import execute_link_analysis
from rasid_ai.token_budget import TokenBudgetExceeded


class LinkExecutorTests(unittest.IsolatedAsyncioTestCase):

    async def execute(self):
        return await execute_link_analysis(
            "https://example.org",
            contract=Mock(),
            link_agent=AsyncMock(),
            writer_agent=AsyncMock(),
            token_limit=6000,
        )

    async def test_pipeline_execution_and_budget_isolation(self):
        with (
            patch(
                "rasid_ai.link_executor.run_link_pipeline",
                new_callable=AsyncMock,
            ) as pipeline,
            patch(
                "rasid_ai.link_executor.extract_pipeline_response",
                return_value={"fixture": True},
            ) as extract,
        ):
            self.assertEqual(await self.execute(), {"fixture": True})
            first = pipeline.await_args.kwargs["budget"]

            await self.execute()
            second = pipeline.await_args.kwargs["budget"]

            self.assertIsNot(first, second)
            self.assertEqual(first.remaining, 6000)
            self.assertEqual(second.remaining, 6000)
            self.assertEqual(
                pipeline.await_args.kwargs["timeout_seconds"], 20
            )
            self.assertEqual(
                extract.call_args.kwargs["input_type"], "link"
            )

    async def test_privacy_failure_propagates(self):
        with patch(
            "rasid_ai.link_executor.run_link_pipeline",
            side_effect=ServiceError("pii_scrub_failed"),
        ):
            with self.assertRaises(ServiceError) as caught:
                await self.execute()

        self.assertEqual(caught.exception.code, "pii_scrub_failed")

    async def test_analysis_timeout(self):
        async def slow_pipeline(*args, **kwargs):
            await asyncio.sleep(1)

        with (
            patch(
                "rasid_ai.link_executor.LINK_TIMEOUT_SECONDS", 0.01
            ),
            patch(
                "rasid_ai.link_executor.run_link_pipeline",
                side_effect=slow_pipeline,
            ),
        ):
            with self.assertRaises(ServiceError) as caught:
                await self.execute()

        self.assertEqual(caught.exception.code, "ai_timeout")

    async def test_budget_exhaustion(self):
        with patch(
            "rasid_ai.link_executor.run_link_pipeline",
            side_effect=TokenBudgetExceeded,
        ):
            with self.assertRaises(ServiceError) as caught:
                await self.execute()

        self.assertEqual(caught.exception.code, "internal_error")

    async def test_cancellation_propagates(self):
        with patch(
            "rasid_ai.link_executor.run_link_pipeline",
            side_effect=asyncio.CancelledError,
        ):
            with self.assertRaises(asyncio.CancelledError):
                await self.execute()
