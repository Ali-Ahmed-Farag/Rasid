"""Verify bilingual short-OCR responses and analysis bypass."""

import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.image_pipeline import run_image_pipeline
from rasid_ai.response_contract import (
    BilingualDraftResponseContract,
    ResponseContract,
)
from rasid_ai.short_ocr import short_ocr_response
from rasid_ai.token_budget import ScanTokenBudget


ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "drafts/1.1.0-draft"


class BilingualShortOcrTests(unittest.TestCase):

    def setUp(self):
        self.active = ResponseContract(ROOT / "openapi.yaml")
        self.draft = BilingualDraftResponseContract(
            DRAFT / "openapi.yaml"
        )

        self.expected = json.loads(
            (DRAFT / "stub-responses/empty-ocr.json").read_text(
                encoding="utf-8"
            )
        )

    def test_empty_text_matches_draft_fixture(self):
        self.assertEqual(
            short_ocr_response("", contract=self.draft),
            self.expected,
        )

    def test_active_response_remains_unchanged(self):
        expected = json.loads(
            (ROOT / "stub-responses/empty-ocr.json").read_text(
                encoding="utf-8"
            )
        )

        self.assertEqual(
            short_ocr_response("", contract=self.active),
            expected,
        )

    def test_whitespace_only_returns_bilingual_response(self):
        for text in (" ", "\n\t", "\u00a0\u2003"):
            with self.subTest(text=text):
                self.assertEqual(
                    short_ocr_response(text, contract=self.draft),
                    self.expected,
                )

    def test_fewer_than_five_code_points_bypasses_analysis(self):
        for text in ("abcd", "سلام", "a b c d", "😀😀😀😀"):
            with self.subTest(text=text):
                self.assertEqual(
                    short_ocr_response(text, contract=self.draft),
                    self.expected,
                )

    def test_five_code_points_continue_analysis(self):
        for text in ("abcde", "مرحبا", "a b c d e", "😀😀😀😀😀"):
            with self.subTest(text=text):
                self.assertIsNone(
                    short_ocr_response(text, contract=self.draft)
                )

    def test_bilingual_summary_has_exact_language_fields(self):
        response = short_ocr_response("", contract=self.draft)

        self.assertEqual(set(response["summary"]), {"ar", "en"})
        self.assertTrue(response["summary"]["ar"].strip())
        self.assertTrue(response["summary"]["en"].strip())

    def test_responses_are_detached(self):
        first = short_ocr_response("", contract=self.draft)
        first["summary"]["ar"] = "Modified"
        first["reasons"].append("Modified")
        first["agents"]["verdictWriter"] = "Failed"

        second = short_ocr_response("", contract=self.draft)

        self.assertEqual(second, self.expected)

    def test_invalid_ocr_output_is_rejected(self):
        for value in (None, 123, b"text", []):
            with self.subTest(value=value):
                with self.assertRaises(ServiceError) as caught:
                    short_ocr_response(
                        value, contract=self.draft
                    )

                self.assertEqual(
                    caught.exception.code, "image_unsupported"
                )

    def test_invalid_contract_is_rejected(self):
        with self.assertRaises(ServiceError) as caught:
            short_ocr_response("", contract=None)

        self.assertEqual(
            caught.exception.code, "internal_error"
        )


class BilingualShortOcrPipelineTests(
    unittest.IsolatedAsyncioTestCase
):

    def setUp(self):
        self.contract = BilingualDraftResponseContract(
            DRAFT / "openapi.yaml"
        )
        self.ocr = AsyncMock(return_value="")
        self.analyze = AsyncMock()
        self.budget = ScanTokenBudget(100)

        self.expected = json.loads(
            (DRAFT / "stub-responses/empty-ocr.json").read_text(
                encoding="utf-8"
            )
        )

    async def run_pipeline(self):
        return await run_image_pipeline(
            b"fictional-image",
            ocr=self.ocr,
            analyze_text=self.analyze,
            contract=self.contract,
            budget=self.budget,
            timeout_seconds=1,
        )

    async def test_blank_image_bypasses_analysis(self):
        result = await self.run_pipeline()

        self.assertEqual(result.response, self.expected)
        self.assertIsNone(result.pipeline)
        self.ocr.assert_awaited_once()
        self.analyze.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_short_ocr_does_not_expose_raw_text(self):
        self.ocr.return_value = "1234"

        result = await self.run_pipeline()

        self.assertEqual(result.response, self.expected)
        self.assertEqual(result.response["ocrText"], "")
        self.assertNotIn("1234", json.dumps(result.response))
        self.analyze.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_readable_text_reaches_analysis(self):
        self.ocr.return_value = "Readable fictional text"
        self.analyze.side_effect = ServiceError("pii_scrub_failed")

        with self.assertRaises(ServiceError) as caught:
            await self.run_pipeline()

        self.assertEqual(
            caught.exception.code, "pii_scrub_failed"
        )
        self.analyze.assert_awaited_once()

        args = self.analyze.await_args

        self.assertEqual(
            args.args[0], "Readable fictional text"
        )
        self.assertIs(args.kwargs["budget"], self.budget)
        self.assertGreater(args.kwargs["timeout_seconds"], 0)
        self.assertEqual(self.budget.charged, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
