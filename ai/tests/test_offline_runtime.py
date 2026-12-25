"""Verify the offline integration runtime."""

import os
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from rasid_ai.runtime import create_offline_runtime_app


HEADERS = {"X-Service-Key": "synthetic-test-key"}


class OfflineRuntimeTests(unittest.TestCase):

    def make_app(self):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": "offline-integration",
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
        }, clear=True):
            return create_offline_runtime_app()

    def assert_unsure(self, response):
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["verdict"], "Unsure")
        self.assertIsNone(result["category"])
        self.assertEqual(result["confidence"], 0)
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["reasons"], [])
        return result

    def test_health(self):
        with TestClient(self.make_app()) as client:
            response = client.get("/v1/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "degraded")

    def test_text(self):
        with TestClient(self.make_app()) as client:
            for text in ("رسالة تجريبية", "English text", "Mixed عربي"):
                response = client.post(
                    "/v1/analyze/text",
                    json={"content": text},
                    headers=HEADERS,
                )
                result = self.assert_unsure(response)
                self.assertEqual(result["agents"], {
                    "messageAnalyzer": "Failed",
                    "linkChecker": "Skipped",
                    "factResearcher": "Skipped",
                    "verdictWriter": "Succeeded",
                })

    def test_link(self):
        with TestClient(self.make_app()) as client:
            response = client.post(
                "/v1/analyze/link",
                json={"url": "https://example.org"},
                headers=HEADERS,
            )
        result = self.assert_unsure(response)
        self.assertEqual(result["agents"], {
            "messageAnalyzer": "Skipped",
            "linkChecker": "Failed",
            "factResearcher": "Skipped",
            "verdictWriter": "Succeeded",
        })

    def test_short_image(self):
        with patch(
            "rasid_ai.offline_executors.runtime_ocr",
            new_callable=AsyncMock,
            return_value="",
        ):
            with TestClient(self.make_app()) as client:
                response = client.post(
                    "/v1/analyze/image",
                    files={"file": ("test.png", b"test", "image/png")},
                    headers=HEADERS,
                )
        result = self.assert_unsure(response)
        self.assertEqual(result["ocrText"], "")
        self.assertEqual(
            set(result["agents"].values()), {"Skipped"}
        )

    def test_readable_image(self):
        for text in ("Synthetic OCR text", "نص عربي تجريبي"):
            with patch(
                "rasid_ai.offline_executors.runtime_ocr",
                new_callable=AsyncMock,
                return_value=text,
            ):
                with TestClient(self.make_app()) as client:
                    response = client.post(
                        "/v1/analyze/image",
                        files={"file": ("test.png", b"test", "image/png")},
                        headers=HEADERS,
                    )
            result = self.assert_unsure(response)
            self.assertEqual(result["ocrText"], text)
            self.assertEqual(
                result["agents"]["messageAnalyzer"], "Failed"
            )

    def test_authentication(self):
        with TestClient(self.make_app()) as client:
            for route in ("text", "link", "image"):
                response = client.post(f"/v1/analyze/{route}")
                self.assertEqual(response.status_code, 401)
                self.assertEqual(
                    response.json()["code"], "unauthorized"
                )
