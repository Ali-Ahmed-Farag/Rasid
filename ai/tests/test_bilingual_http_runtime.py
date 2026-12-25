"""Verify explicit bilingual HTTP runtime isolation."""

import os
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from rasid_ai.runtime import create_offline_runtime_app


HEADERS = {"X-Service-Key": "synthetic-test-key"}


class BilingualHttpRuntimeTests(unittest.TestCase):

    def make_app(self, mode="offline-bilingual-draft"):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": mode,
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
        }, clear=True):
            return create_offline_runtime_app()

    def assert_bilingual(self, response):
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["verdict"], "Unsure")
        self.assertIsNone(result["category"])
        self.assertEqual(result["confidence"], 0)
        self.assertEqual(set(result["summary"]), {"ar", "en"})
        self.assertTrue(result["summary"]["ar"].strip())
        self.assertTrue(result["summary"]["en"].strip())
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["reasons"], [])
        return result

    def test_bilingual_health(self):
        with TestClient(self.make_app()) as client:
            result = client.get("/v1/health").json()
        self.assertEqual(result["status"], "degraded")
        self.assertEqual(result["version"], "0.1.0-offline-bilingual-draft")

    def test_bilingual_text(self):
        with TestClient(self.make_app()) as client:
            for text in ("رسالة تجريبية", "English test", "Mixed عربي"):
                self.assert_bilingual(client.post(
                    "/v1/analyze/text",
                    json={"content": text},
                    headers=HEADERS,
                ))

    def test_active_contract_unchanged(self):
        with TestClient(self.make_app("offline-integration")) as client:
            response = client.post(
                "/v1/analyze/text",
                json={"content": "Synthetic text"},
                headers=HEADERS,
            )
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.json()["summary"], str)

    def test_bilingual_link(self):
        with TestClient(self.make_app()) as client:
            self.assert_bilingual(client.post(
                "/v1/analyze/link",
                json={"url": "https://example.org"},
                headers=HEADERS,
            ))

    def test_bilingual_image(self):
        for text in ("", "English OCR text", "نص عربي تجريبي"):
            with self.subTest(text=text):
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
                result = self.assert_bilingual(response)
                self.assertEqual(result["ocrText"], text)

    def test_authentication(self):
        with TestClient(self.make_app()) as client:
            for route in ("text", "link", "image"):
                response = client.post(f"/v1/analyze/{route}")
                self.assertEqual(response.status_code, 401)
