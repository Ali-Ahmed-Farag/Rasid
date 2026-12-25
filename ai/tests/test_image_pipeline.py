"""Verify OCR bypass, internal image responses and deadline handling."""

import asyncio
import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from rasid_ai.agent_runner import AgentOutcome
from rasid_ai.errors import ServiceError
from rasid_ai.image_pipeline import run_image_pipeline
from rasid_ai.orchestrator import AGENT_ORDER, PipelineResult
from rasid_ai.response_contract import ResponseContract
from rasid_ai.token_budget import ScanTokenBudget
from rasid_ai.writer_assembly import WriterAssembly


ROOT = Path(__file__).resolve().parents[1]


class ImagePipelineTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.budget = ScanTokenBudget(100)
        self.ocr = AsyncMock(return_value="نص واضح للصورة")
        self.analyze = AsyncMock()
        self.fields = json.loads(
            (ROOT / "stub-responses/safe.json").read_text(
                encoding="utf-8"
            )
        )
        agents = dict.fromkeys(AGENT_ORDER, "Succeeded")
        self.fields["agents"] = agents
        self.pipeline = PipelineResult(tuple(
            (
                name,
                AgentOutcome(
                    "Succeeded",
                    WriterAssembly(self.fields, ())
                    if name == "verdictWriter" else None,
                ),
            )
            for name in AGENT_ORDER
        ))
        self.analyze.return_value = self.pipeline

    async def execute(self, **overrides):
        options = {
            "ocr": self.ocr,
            "analyze_text": self.analyze,
            "contract": self.contract,
            "budget": self.budget,
            "timeout_seconds": 5,
        }
        options.update(overrides)
        return await run_image_pipeline(b"fictional-image", **options)

    async def test_short_ocr_bypasses_all_analysis(self):
        self.ocr.return_value = "ا ب ج د"

        result = await self.execute()

        self.analyze.assert_not_called()
        self.assertIsNone(result.pipeline)
        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertIsNone(result.response["category"])
        self.assertEqual(result.response["confidence"], 0)
        self.assertEqual(result.response["ocrText"], "")
        self.assertEqual(
            set(result.response["agents"].values()), {"Skipped"}
        )
        self.assertEqual(self.budget.charged, 0)

    async def test_exactly_five_characters_trigger_analysis(self):
        self.ocr.return_value = "مرحبا"

        result = await self.execute()

        self.analyze.assert_awaited_once()
        self.assertEqual(self.analyze.await_args.args, ("مرحبا",))
        self.assertIs(
            self.analyze.await_args.kwargs["budget"], self.budget
        )
        self.assertEqual(result.response["ocrText"], "مرحبا")
        self.contract.validate(result.response, input_type="image")

    async def test_full_text_is_analyzed_but_returned_ocr_is_capped(self):
        text = "ا" * 20001
        self.ocr.return_value = text

        result = await self.execute()

        self.assertEqual(self.analyze.await_args.args, (text,))
        self.assertEqual(result.response["ocrText"], text[:20000])
        self.assertIsNone(self.fields["ocrText"])
        self.assertNotIn(text, repr(result))

    async def test_ocr_failure_is_sanitized_and_stops_analysis(self):
        self.ocr.side_effect = RuntimeError("PRIVATE_IMAGE_SENTINEL")

        with self.assertRaises(ServiceError) as caught:
            await self.execute()

        self.assertEqual(caught.exception.code, "image_unsupported")
        self.assertIsNone(caught.exception.__context__)
        self.assertNotIn("PRIVATE_IMAGE_SENTINEL", str(caught.exception))
        self.analyze.assert_not_called()

    async def test_ocr_timeout_cancels_and_stops_analysis(self):
        cancelled = asyncio.Event()

        async def blocked(*args, **kwargs):
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        self.ocr.side_effect = blocked

        with self.assertRaises(ServiceError) as caught:
            await self.execute(timeout_seconds=0.05)

        self.assertEqual(caught.exception.code, "ai_timeout")
        self.assertTrue(cancelled.is_set())
        self.analyze.assert_not_called()

    async def test_privacy_error_from_analysis_propagates(self):
        error = ServiceError("pii_scrub_failed")
        self.analyze.side_effect = error

        with self.assertRaises(ServiceError) as caught:
            await self.execute()

        self.assertIs(caught.exception, error)

    async def test_bidi_ocr_fails_closed_before_analysis(self):
        samples = (
            "Contact synthetic\u200e@example.com",
            "Contact synthetic\u200f@example.com",
            "تواصل عبر synthetic\u200e@example.com",
            "تواصل عبر synthetic\u200f@example.com",
            "اتصل على 010\u200e00000000",
            "اتصل على 010\u200f00000000",
            "Rasid \u200eاختبار",
            "Rasid \u200fاختبار",
        )

        for sample in samples:
            with self.subTest():
                self.ocr.return_value = sample

                with self.assertRaises(ServiceError) as caught:
                    await self.execute()

                self.assertEqual(
                    caught.exception.code, "pii_scrub_failed"
                )
                self.assertNotIn(sample, str(caught.exception))
                self.analyze.assert_not_awaited()
                self.assertEqual(self.budget.charged, 0)

    async def test_short_bidi_ocr_remains_local(self):
        self.ocr.return_value = "a\u200eب"

        result = await self.execute()

        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertEqual(result.response["ocrText"], "")
        self.analyze.assert_not_awaited()
        self.assertEqual(self.budget.charged, 0)

    async def test_cancellation_during_ocr_is_preserved(self):
        self.ocr.side_effect = asyncio.CancelledError()

        with self.assertRaises(asyncio.CancelledError):
            await self.execute()

        self.analyze.assert_not_called()

    async def test_failed_writer_produces_no_fallback_response(self):
        outcomes = dict(self.pipeline.outcomes)
        outcomes["verdictWriter"] = AgentOutcome(
            "Failed", error_code="ai_unavailable"
        )
        self.analyze.return_value = PipelineResult(
            tuple(outcomes.items())
        )

        result = await self.execute()

        self.assertIsNone(result.response)
        self.assertEqual(
            result.pipeline.agents["verdictWriter"], "Failed"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
