"""Verify BD-95 processing in the offline integration runtime."""

import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.offline_executors import build_offline_executors
from rasid_ai.response_contract import ResponseContract
from rasid_ai.shared_pii import SharedPii
from rasid_ai.unicode_privacy import BLOCKED_MARKS


ROOT = Path(__file__).resolve().parents[1]


class BD95PipelineIntegrationTests(
    unittest.IsolatedAsyncioTestCase
):

    def setUp(self):
        self.shared = SharedPii(
            Path("/de/contracts/pii/patterns.json")
        )
        self.contract = ResponseContract(ROOT / "openapi.yaml")

    def executors(self, scrubber=None):
        return build_offline_executors(
            contract=self.contract,
            token_limit=100,
            scrubber=scrubber,
        )

    async def test_marked_text_continues_with_shared_pii(self):
        executors = self.executors(self.shared.scrub)

        for prefix in (
            "Contact ",
            "تواصل عبر ",
            "ابعتلي على ",
            "Rasid تواصل ",
        ):
            for mark in BLOCKED_MARKS:
                content = (
                    mark + prefix
                    + "synthetic" + mark + "@example.com"
                )

                result = await executors.text(content)

                self.assertEqual(result["verdict"], "Unsure")
                self.assertNotIn(
                    "example.com", str(result)
                )

    async def test_marked_ocr_continues_with_shared_pii(self):
        for prefix in (
            "Contact ",
            "تواصل عبر ",
            "ابعتلي على ",
            "Rasid تواصل ",
        ):
            for mark in BLOCKED_MARKS:
                content = (
                    mark + prefix
                    + "synthetic" + mark + "@example.com"
                )

                with patch(
                    "rasid_ai.offline_executors.runtime_ocr",
                    new=AsyncMock(return_value=content),
                ):
                    executors = self.executors(
                        self.shared.scrub
                    )

                    result = await executors.image(
                        b"fictional-image"
                    )

                self.assertEqual(result["verdict"], "Unsure")
                self.assertEqual(result["ocrText"], content)

    async def test_missing_shared_pii_retains_rejection(self):
        executors = self.executors()

        for mark in BLOCKED_MARKS:
            with self.assertRaises(ServiceError) as caught:
                await executors.text(
                    "Ordinary message" + mark
                )

            self.assertEqual(
                caught.exception.code, "pii_scrub_failed"
            )

    async def test_shared_failure_blocks_text_and_image(self):
        self.shared._scrub = Mock(
            side_effect=RuntimeError("private-sentinel")
        )

        executors = self.executors(self.shared.scrub)

        with self.assertRaises(ServiceError) as caught:
            await executors.text("Ordinary message\u200e")

        self.assertEqual(
            caught.exception.code, "pii_scrub_failed"
        )

        with patch(
            "rasid_ai.offline_executors.runtime_ocr",
            new=AsyncMock(
                return_value="Rasid رسالة عادية\u200f"
            ),
        ):
            executors = self.executors(self.shared.scrub)

            with self.assertRaises(ServiceError) as caught:
                await executors.image(b"fictional-image")

            self.assertEqual(
                caught.exception.code, "pii_scrub_failed"
            )

    async def test_marked_urls_remain_rejected(self):
        executors = self.executors(self.shared.scrub)

        for mark in BLOCKED_MARKS:
            with self.assertRaises(ServiceError) as caught:
                await executors.link(
                    "https://example.com/a" + mark
                )

            self.assertEqual(
                caught.exception.code, "pii_scrub_failed"
            )


if __name__ == "__main__":
    unittest.main()
