"""Verify provisional H-06 HTTP and OCR character boundaries."""

import json
import os
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from PIL import Image

from rasid_ai.errors import ServiceError
from rasid_ai.image_upload import IMAGE_LIMITS
from rasid_ai.image_validation import decode_image
from rasid_ai.image_pipeline import run_image_pipeline
from rasid_ai.response_contract import (
    ResponseContract,
    BilingualDraftResponseContract,
)
from rasid_ai.runtime import create_runtime_app
from rasid_ai.token_budget import ScanTokenBudget


ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "drafts/1.1.0-draft"
ROUTE = "/v1/analyze/image"
HEADERS = {"X-Service-Key": "synthetic-test-key"}


class H06HttpBoundaryTests(unittest.TestCase):

    def setUp(self):
        with Image.new("RGB", (32, 32), "white") as image:
            with BytesIO() as buffer:
                image.save(buffer, format="PNG")
                self.data = buffer.getvalue()

        self.contract = ResponseContract(ROOT / "openapi.yaml")

        self.fixture = json.loads(
            (ROOT / "stub-responses/empty-ocr.json").read_text()
        )

    def make_app(self, executor):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": "offline-integration",
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
        }, clear=True):
            return create_runtime_app(image_executor=executor)

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.json()["code"], code)
        self.assertEqual(
            response.headers["X-Request-Id"],
            response.json()["traceId"],
        )

    def padded_image(self, size):
        return self.data + b"\x00" * (size - len(self.data))

    async def validate_upload(self, upload):
        with decode_image(
            upload.data,
            media_type=upload.media_type,
            limits=IMAGE_LIMITS,
        ) as image:
            self.assertEqual(image.size, (32, 32))

        return self.fixture

    def test_exact_file_limit_over_http(self):
        data = self.padded_image(IMAGE_LIMITS.max_bytes)

        executor = AsyncMock(side_effect=self.validate_upload)

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                files={"file": ("test.png", data, "image/png")},
                headers=HEADERS,
            )

        self.assertEqual(response.status_code, 200)
        executor.assert_awaited_once()

        self.assertEqual(
            len(executor.await_args.args[0].data),
            IMAGE_LIMITS.max_bytes,
        )

    def test_chunked_upload_boundaries(self):
        prefix = (
            b"--rasid-h06\r\n"
            b'Content-Disposition: form-data; name="file"; '
            b'filename="test.png"\r\n'
            b"Content-Type: image/png\r\n\r\n"
        )
        suffix = b"\r\n--rasid-h06--\r\n"

        for extra in (0, 1):
            with self.subTest(extra=extra):
                data = self.padded_image(
                    IMAGE_LIMITS.max_bytes + extra
                )

                def chunks():
                    yield prefix
                    for offset in range(0, len(data), 65536):
                        yield data[offset:offset + 65536]
                    yield suffix

                executor = AsyncMock(
                    side_effect=self.validate_upload
                )

                with TestClient(self.make_app(executor)) as client:
                    response = client.post(
                        ROUTE,
                        content=chunks(),
                        headers={
                            **HEADERS,
                            "Content-Type":
                                "multipart/form-data; boundary=rasid-h06",
                        },
                    )

                if extra:
                    self.assert_error(
                        response, 413, "file_too_large"
                    )
                    executor.assert_not_awaited()
                else:
                    self.assertEqual(response.status_code, 200)
                    executor.assert_awaited_once()

    def test_short_ocr_http_bypasses_analysis(self):
        for text in ("abcd", "سلام", "aبcد", "ا ب ج د"):
            with self.subTest(text=text):
                ocr = AsyncMock(return_value=text)
                analyze = AsyncMock()
                budget = ScanTokenBudget(100)

                async def executor(upload):
                    result = await run_image_pipeline(
                        upload.data,
                        ocr=ocr,
                        analyze_text=analyze,
                        contract=self.contract,
                        budget=budget,
                        timeout_seconds=5,
                    )
                    return result.response

                with TestClient(self.make_app(executor)) as client:
                    response = client.post(
                        ROUTE,
                        files={
                            "file": (
                                "test.png", self.data, "image/png"
                            )
                        },
                        headers=HEADERS,
                    )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), self.fixture)
                ocr.assert_awaited_once()
                analyze.assert_not_awaited()
                self.assertEqual(budget.charged, 0)

    def test_five_characters_reach_privacy_boundary(self):
        for text in ("abcde", "مرحبا", "aبcده"):
            with self.subTest(text=text):
                ocr = AsyncMock(return_value=text)
                analyze = AsyncMock(
                    side_effect=ServiceError("pii_scrub_failed")
                )

                async def executor(upload):
                    result = await run_image_pipeline(
                        upload.data,
                        ocr=ocr,
                        analyze_text=analyze,
                        contract=self.contract,
                        budget=ScanTokenBudget(100),
                        timeout_seconds=5,
                    )
                    return result.response

                with TestClient(self.make_app(executor)) as client:
                    response = client.post(
                        ROUTE,
                        files={
                            "file": (
                                "test.png", self.data, "image/png"
                            )
                        },
                        headers=HEADERS,
                    )

                self.assert_error(
                    response, 422, "pii_scrub_failed"
                )
                analyze.assert_awaited_once()
                self.assertEqual(
                    analyze.await_args.args, (text,)
                )

    def test_bidi_ocr_returns_safe_422(self):
        for text in (
            "Contact synthetic\u200e@example.com",
            "تواصل عبر synthetic\u200f@example.com",
            "Rasid \u200fاختبار",
        ):
            with self.subTest():
                ocr = AsyncMock(return_value=text)
                analyze = AsyncMock()
                budget = ScanTokenBudget(100)

                async def executor(upload):
                    result = await run_image_pipeline(
                        upload.data,
                        ocr=ocr,
                        analyze_text=analyze,
                        contract=self.contract,
                        budget=budget,
                        timeout_seconds=5,
                    )
                    return result.response

                with TestClient(self.make_app(executor)) as client:
                    response = client.post(
                        ROUTE,
                        files={
                            "file": (
                                "test.png", self.data, "image/png"
                            )
                        },
                        headers=HEADERS,
                    )

                self.assert_error(
                    response, 422, "pii_scrub_failed"
                )
                self.assertNotIn(text, response.text)
                analyze.assert_not_awaited()
                self.assertEqual(budget.charged, 0)

    def test_engine_failure_is_not_short_success(self):
        ocr = AsyncMock(
            side_effect=ServiceError("internal_error")
        )
        analyze = AsyncMock()

        async def executor(upload):
            result = await run_image_pipeline(
                upload.data,
                ocr=ocr,
                analyze_text=analyze,
                contract=self.contract,
                budget=ScanTokenBudget(100),
                timeout_seconds=5,
            )
            return result.response

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                files={"file": ("test.png", self.data, "image/png")},
                headers=HEADERS,
            )

        self.assert_error(response, 500, "internal_error")
        analyze.assert_not_awaited()


class H06BilingualBoundaryTests(
    unittest.IsolatedAsyncioTestCase
):

    async def test_multilingual_four_and_five_characters(self):
        contract = BilingualDraftResponseContract(
            DRAFT / "openapi.yaml"
        )

        for short, readable in (
            ("abcd", "abcde"),
            ("سلام", "مرحبا"),
            ("aبcد", "aبcده"),
        ):
            with self.subTest(short=short, readable=readable):
                ocr = AsyncMock(return_value=short)
                analyze = AsyncMock(
                    side_effect=ServiceError("pii_scrub_failed")
                )
                budget = ScanTokenBudget(100)

                async def execute():
                    return await run_image_pipeline(
                        b"synthetic-image",
                        ocr=ocr,
                        analyze_text=analyze,
                        contract=contract,
                        budget=budget,
                        timeout_seconds=5,
                    )

                result = await execute()

                self.assertEqual(
                    set(result.response["summary"]), {"ar", "en"}
                )
                self.assertEqual(result.response["verdict"], "Unsure")
                self.assertIsNone(result.response["category"])
                self.assertEqual(result.response["confidence"], 0)
                self.assertEqual(result.response["ocrText"], "")
                self.assertEqual(
                    set(result.response["agents"].values()),
                    {"Skipped"},
                )
                analyze.assert_not_awaited()

                ocr.return_value = readable

                with self.assertRaises(ServiceError) as caught:
                    await execute()

                self.assertEqual(
                    caught.exception.code, "pii_scrub_failed"
                )
                analyze.assert_awaited_once()
                self.assertEqual(
                    analyze.await_args.args, (readable,)
                )
                self.assertEqual(budget.charged, 0)


if __name__ == "__main__":
    unittest.main()
