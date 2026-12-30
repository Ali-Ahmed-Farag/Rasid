"""Verify real shared PII failures through the offline HTTP runtime."""

import io
import json
import os
import unittest
from contextlib import ExitStack, redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from pii import load_patterns, scrub, ScrubFailedError

from rasid_ai.runtime import create_offline_runtime_app
from rasid_ai.shared_pii import SharedPii
from rasid_ai.errors import ServiceError


ROOT = Path("/de/contracts/pii")
PATTERNS = ROOT / "patterns.json"

HEADERS = {"X-Service-Key": "synthetic-test-key"}

MODES = (
    "offline-integration",
    "offline-bilingual-draft",
)


class RealFailClosedRoutes(unittest.TestCase):

    def setUp(self):
        self.patterns = load_patterns(PATTERNS)
        self.shared = SharedPii(PATTERNS)

    def assert_real_failure(self, value):
        with self.assertRaises(ScrubFailedError):
            scrub(value, self.patterns)

        with self.assertRaises(ServiceError) as caught:
            self.shared.scrub(value)

        self.assertEqual(caught.exception.code, "pii_scrub_failed")

    def exercise(self, mode, route, value):

        self.assert_real_failure(value)

        output = io.StringIO()

        with ExitStack() as stack:

            stack.enter_context(redirect_stdout(output))
            stack.enter_context(redirect_stderr(output))

            stack.enter_context(patch.dict(os.environ, {
                "RASID_AI_RUNTIME_MODE": mode,
                "RASID_AI_SERVICE_KEY": "synthetic-test-key",
                "RASID_PII_PATTERNS_PATH": str(PATTERNS),
            }, clear=True))

            downstream = {}

            for name in (
                "offline_message",
                "offline_links",
                "offline_research",
                "offline_writer",
                "offline_bilingual_writer",
            ):
                downstream[name] = stack.enter_context(
                    patch(
                        "rasid_ai.offline_executors." + name,
                        new_callable=AsyncMock,
                    )
                )

            ocr = stack.enter_context(
                patch(
                    "rasid_ai.offline_executors.runtime_ocr",
                    new_callable=AsyncMock,
                    return_value=value,
                )
            )

            app = create_offline_runtime_app()

            self.assertIsNotNone(app.state.shared_pii)

            with TestClient(app) as client:

                if route == "text":
                    response = client.post(
                        "/v1/analyze/text",
                        json={"content": value},
                        headers=HEADERS,
                    )

                elif route == "link":
                    response = client.post(
                        "/v1/analyze/link",
                        json={"url": value},
                        headers=HEADERS,
                    )

                else:
                    response = client.post(
                        "/v1/analyze/image",
                        files={
                            "file": (
                                "fixture.png",
                                b"test",
                                "image/png",
                            )
                        },
                        headers=HEADERS,
                    )

            self.assertEqual(response.status_code, 422)
            self.assertEqual(
                response.json()["code"],
                "pii_scrub_failed",
            )

            for name, agent in downstream.items():
                self.assertEqual(
                    agent.call_count, 0,
                    f"Unexpected downstream call: {name}",
                )

            self.assertEqual(
                ocr.call_count,
                1 if route == "image" else 0,
            )

        logs = output.getvalue()

        self.assertTrue(logs.strip())

        for sensitive in (
            value,
            "123456789",
            "299[PHONE]",
            "29901011234567",
            "synthetic-test-key",
        ):
            self.assertFalse(
                sensitive in logs,
                "Sensitive content found in logs",
            )

            self.assertFalse(
                sensitive in response.text,
                "Sensitive content found in response",
            )

    def test_ds15_text_candidate(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                self.exercise(mode, "text", "29901011234567")

    def test_ds15_link_candidate(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                self.exercise(
                    mode,
                    "link",
                    "https://example.org/29901011234567",
                )

    def test_ds15_image_candidate(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                self.exercise(mode, "image", "29901011234567")

    def test_text_real_scrub_failure(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                self.exercise(mode, "text", "ID:123456789XYZ")

    def test_link_real_scrub_failure(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                self.exercise(
                    mode,
                    "link",
                    "https://example.org/ID:123456789XYZ",
                )

    def test_image_real_scrub_failure(self):
        for mode in MODES:
            with self.subTest(mode=mode):
                self.exercise(mode, "image", "ID:123456789XYZ")
