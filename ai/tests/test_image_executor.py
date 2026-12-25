"""Verify image execution through the existing OCR pipeline."""

import asyncio
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.image_executor import execute_image_analysis
from rasid_ai.response_contract import ResponseContract


ROOT = Path(__file__).resolve().parents[1]


class ImageExecutorTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.ocr = AsyncMock(return_value="")
        self.analyze = AsyncMock()

    async def execute(self):
        return await execute_image_analysis(
            b"synthetic",
            contract=self.contract,
            ocr=self.ocr,
            analyze_text=self.analyze,
            token_limit=6000,
        )

    async def test_short_ocr_bypasses_agents(self):
        response = await self.execute()

        self.assertEqual(response["verdict"], "Unsure")
        self.assertIsNone(response["category"])
        self.assertEqual(response["confidence"], 0)
        self.assertEqual(response["ocrText"], "")
        self.assertEqual(
            set(response["agents"].values()), {"Skipped"}
        )
        self.analyze.assert_not_awaited()

    async def test_privacy_failure(self):
        self.ocr.return_value = "Synthetic readable text"
        self.analyze.side_effect = ServiceError("pii_scrub_failed")

        with self.assertRaises(ServiceError) as caught:
            await self.execute()

        self.assertEqual(caught.exception.code, "pii_scrub_failed")

    async def test_timeout(self):
        async def slow_ocr(*args, **kwargs):
            await asyncio.sleep(1)

        self.ocr.side_effect = slow_ocr

        with patch(
            "rasid_ai.image_executor.IMAGE_TIMEOUT_SECONDS", 0.01
        ):
            with self.assertRaises(ServiceError) as caught:
                await self.execute()

        self.assertEqual(caught.exception.code, "ai_timeout")

    async def test_cancellation(self):
        self.ocr.side_effect = asyncio.CancelledError()

        with self.assertRaises(asyncio.CancelledError):
            await self.execute()

        self.analyze.assert_not_awaited()
