"""Exercise the real local OCR engine using synthetic images."""

import unittest
from pathlib import Path
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from rasid_ai.image_validation import ImageLimits
from rasid_ai.ocr_adapter import extract_ocr_text


class LocalOcrTests(unittest.IsolatedAsyncioTestCase):

    async def recognize(self, text, direction):
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 48
        )
        with Image.new("RGB", (1200, 300), "white") as image:
            ImageDraw.Draw(image).text(
                (40, 45), text, font=font,
                fill="black", direction=direction,
            )
            with BytesIO() as buffer:
                image.save(buffer, format="PNG")
                return await extract_ocr_text(
                    buffer.getvalue(),
                    media_type="image/png",
                    limits=ImageLimits(10485760, 4096, 16000000),
                    memory_bytes=512 * 1024 * 1024,
                    cpu_seconds=10,
                    timeout_seconds=15,
                    max_output_bytes=262144,
                )

    async def test_english(self):
        expected = "Rasid local OCR test"
        self.assertEqual(await self.recognize(expected, "ltr"), expected)

    async def test_arabic(self):
        expected = "اختبار قراءة النص العربي"
        self.assertEqual(await self.recognize(expected, "rtl"), expected)

    async def test_mixed_language(self):
        expected = "Rasid اختبار"
        actual = await self.recognize(expected, "ltr")
        self.assertEqual(actual, "Rasid \u200fاختبار\u200e")
        self.assertEqual(
            actual.replace("\u200e", "").replace("\u200f", ""),
            expected,
        )

    async def test_multiline(self):
        expected = "Verify your message\nProtect your account"
        actual = await self.recognize(expected, "ltr")
        self.assertEqual(actual.split(), expected.split())

    async def test_invalid_images(self):
        from rasid_ai.errors import ServiceError

        cases = (
            (b"x" * 1025, "image/png", "file_too_large"),
            (b"invalid", "image/png", "unsupported_media_type"),
            (b"\x89PNG\r\n\x1a\n", "image/png", "image_unsupported"),
        )

        for data, media_type, expected in cases:
            with self.subTest(expected=expected):
                with self.assertRaises(ServiceError) as caught:
                    await extract_ocr_text(
                        data,
                        media_type=media_type,
                        limits=ImageLimits(1024, 4096, 16000000),
                        memory_bytes=512 * 1024 * 1024,
                        cpu_seconds=10,
                        timeout_seconds=15,
                        max_output_bytes=262144,
                    )
                self.assertEqual(caught.exception.code, expected)

    async def test_dimension_limits(self):
        from rasid_ai.errors import ServiceError

        with Image.new("RGB", (100, 100), "white") as image:
            with BytesIO() as buffer:
                image.save(buffer, format="PNG")
                data = buffer.getvalue()

        for limits in (
            ImageLimits(10485760, 99, 16000000),
            ImageLimits(10485760, 4096, 9999),
        ):
            with self.subTest(limits=limits):
                with self.assertRaises(ServiceError) as caught:
                    await extract_ocr_text(
                        data, media_type="image/png",
                        limits=limits,
                        memory_bytes=512 * 1024 * 1024,
                        cpu_seconds=10,
                        timeout_seconds=15,
                        max_output_bytes=262144,
                    )
                self.assertEqual(
                    caught.exception.code, "image_unsupported"
                )

    async def test_animated_images(self):
        from rasid_ai.errors import ServiceError

        for fmt in ("PNG", "WEBP"):
            with self.subTest(format=fmt):
                with Image.new("RGB", (100, 100), "white") as first:
                    with Image.new("RGB", (100, 100), "black") as second:
                        with BytesIO() as buffer:
                            first.save(
                                buffer, format=fmt,
                                save_all=True, append_images=[second],
                                duration=100, loop=0,
                            )
                            data = buffer.getvalue()

                with self.assertRaises(ServiceError) as caught:
                    await extract_ocr_text(
                        data, media_type=f"image/{fmt.lower()}",
                        limits=ImageLimits(10485760, 4096, 16000000),
                        memory_bytes=512 * 1024 * 1024,
                        cpu_seconds=10,
                        timeout_seconds=15,
                        max_output_bytes=262144,
                    )
                self.assertEqual(
                    caught.exception.code, "image_unsupported"
                )

    async def test_worker_execution_limits(self):
        from rasid_ai.errors import ServiceError

        with Image.new("RGB", (1200, 300), "white") as image:
            ImageDraw.Draw(image).text(
                (40, 45), "Rasid local OCR test", fill="black",
                font=ImageFont.truetype(
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 48
                ),
            )
            with BytesIO() as buffer:
                image.save(buffer, format="PNG")
                data = buffer.getvalue()

        for timeout, output_limit, expected in (
            (0.001, 262144, "ai_timeout"),
            (15, 4, "internal_error"),
        ):
            with self.subTest(expected=expected):
                with self.assertRaises(ServiceError) as caught:
                    await extract_ocr_text(
                        data, media_type="image/png",
                        limits=ImageLimits(10485760, 4096, 16000000),
                        memory_bytes=512 * 1024 * 1024,
                        cpu_seconds=10,
                        timeout_seconds=timeout,
                        max_output_bytes=output_limit,
                    )
                self.assertEqual(caught.exception.code, expected)

    async def test_pipeline_blank_image(self):
        from functools import partial
        from unittest.mock import AsyncMock
        from rasid_ai.image_pipeline import run_image_pipeline
        from rasid_ai.response_contract import ResponseContract
        from rasid_ai.token_budget import ScanTokenBudget

        with Image.new("RGB", (1200, 300), "white") as image:
            with BytesIO() as buffer:
                image.save(buffer, format="PNG")
                data = buffer.getvalue()

        ocr = partial(
            extract_ocr_text,
            media_type="image/png",
            limits=ImageLimits(10485760, 4096, 16000000),
            memory_bytes=512 * 1024 * 1024,
            cpu_seconds=10,
            max_output_bytes=262144,
        )
        analyze = AsyncMock()
        budget = ScanTokenBudget(100)

        result = await run_image_pipeline(
            data, ocr=ocr, analyze_text=analyze,
            contract=ResponseContract(Path("/app/openapi.yaml")),
            budget=budget, timeout_seconds=15,
        )

        analyze.assert_not_called()
        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertIsNone(result.response["category"])
        self.assertEqual(result.response["confidence"], 0)
        self.assertEqual(result.response["ocrText"], "")
        self.assertEqual(set(result.response["agents"].values()), {"Skipped"})
        self.assertEqual(budget.charged, 0)
        self.assertIsNone(result.pipeline)

    async def test_pipeline_privacy_failure(self):
        from functools import partial
        from unittest.mock import AsyncMock
        from rasid_ai.errors import ServiceError
        from rasid_ai.image_pipeline import run_image_pipeline
        from rasid_ai.response_contract import ResponseContract
        from rasid_ai.token_budget import ScanTokenBudget
        from rasid_ai.pii_gate import scrub_text

        expected = "Rasid local OCR test"
        with Image.new("RGB", (1200, 300), "white") as image:
            ImageDraw.Draw(image).text(
                (40, 45), expected, fill="black",
                font=ImageFont.truetype(
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 48
                ),
            )
            with BytesIO() as buffer:
                image.save(buffer, format="PNG")
                data = buffer.getvalue()

        ocr = partial(
            extract_ocr_text,
            media_type="image/png",
            limits=ImageLimits(10485760, 4096, 16000000),
            memory_bytes=512 * 1024 * 1024,
            cpu_seconds=10,
            max_output_bytes=262144,
        )

        provider = AsyncMock()
        budget = ScanTokenBudget(100)

        async def analyze(text, **kwargs):
            self.assertEqual(text, expected)
            cleaned = scrub_text(text, None)
            return await provider(cleaned)

        with self.assertRaises(ServiceError) as caught:
            await run_image_pipeline(
                data, ocr=ocr, analyze_text=analyze,
                contract=ResponseContract(Path("/app/openapi.yaml")),
                budget=budget, timeout_seconds=15,
            )

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        provider.assert_not_called()
        self.assertEqual(budget.charged, 0)
