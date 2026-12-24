"""Verify bounded and authenticated image uploads."""

import json
import os
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from rasid_ai.errors import ServiceError
from rasid_ai.image_upload import ImageUpload
from rasid_ai.runtime import create_runtime_app


ROOT = Path(__file__).resolve().parents[1]
ROUTE = "/v1/analyze/image"
HEADERS = {"X-Service-Key": "synthetic-test-key"}
DATA = b"\x89PNG\r\n\x1a\nsynthetic"


class ImageRouteTests(unittest.TestCase):

    def make_app(self, executor=None):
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

    def upload(self, client, headers=HEADERS):
        return client.post(
            ROUTE,
            files={"file": ("test.png", DATA, "image/png")},
            headers=headers,
        )

    def test_successful_upload(self):
        fixture = json.loads(
            (ROOT / "stub-responses/empty-ocr.json").read_text()
        )
        executor = AsyncMock(return_value=fixture)

        with TestClient(self.make_app(executor)) as client:
            response = self.upload(client)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["verdict"], "Unsure")
        executor.assert_awaited_once()

        image = executor.await_args.args[0]
        self.assertIsInstance(image, ImageUpload)
        self.assertEqual(image.data, DATA)
        self.assertEqual(image.media_type, "image/png")

    def test_missing_authentication(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            response = self.upload(client, headers={})

        self.assert_error(response, 401, "unauthorized")
        executor.assert_not_awaited()

    def test_unconfigured_executor(self):
        with TestClient(self.make_app()) as client:
            response = self.upload(client)

        self.assert_error(response, 503, "ai_unavailable")

    def test_unsupported_media_type(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                files={"file": ("test.txt", b"text", "text/plain")},
                headers=HEADERS,
            )

        self.assert_error(response, 415, "unsupported_media_type")
        executor.assert_not_awaited()

    def test_missing_file(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                files={"other": ("test.png", DATA, "image/png")},
                headers=HEADERS,
            )

        self.assert_error(response, 400, "validation_error")
        executor.assert_not_awaited()

    def test_multiple_files(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                files=[
                    ("file", ("a.png", DATA, "image/png")),
                    ("file", ("b.png", DATA, "image/png")),
                ],
                headers=HEADERS,
            )

        self.assert_error(response, 400, "validation_error")
        executor.assert_not_awaited()

    def test_oversized_file(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                files={"file": (
                    "large.png",
                    b"x" * (10 * 1024 * 1024 + 1),
                    "image/png",
                )},
                headers=HEADERS,
            )

        self.assert_error(response, 413, "file_too_large")
        executor.assert_not_awaited()

    def test_truncated_multipart(self):
        executor = AsyncMock()

        body = (
            b"--rasid-test\r\n"
            b'Content-Disposition: form-data; name="file"; '
            b'filename="test.png"\r\n'
            b"Content-Type: image/png\r\n\r\n"
            + DATA
        )

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                content=body,
                headers={
                    **HEADERS,
                    "Content-Type":
                        "multipart/form-data; boundary=rasid-test",
                },
            )

        self.assert_error(response, 400, "validation_error")
        executor.assert_not_awaited()

    def test_executor_errors(self):
        for code, status in (
            ("image_unsupported", 422),
            ("unsupported_media_type", 415),
            ("pii_scrub_failed", 422),
            ("ai_timeout", 504),
        ):
            with self.subTest(code=code):
                executor = AsyncMock(
                    side_effect=ServiceError(code)
                )

                with TestClient(self.make_app(executor)) as client:
                    response = self.upload(client)

                self.assert_error(response, status, code)

    def test_authentication_before_upload_reading(self):
        with (
            patch(
                "rasid_ai.image_route.read_image_upload",
                new_callable=AsyncMock,
            ) as reader,
            TestClient(self.make_app()) as client,
        ):
            response = self.upload(client, headers={})

        self.assert_error(response, 401, "unauthorized")
        reader.assert_not_awaited()
