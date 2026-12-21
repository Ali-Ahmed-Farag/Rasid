"""Verify the established short-OCR response and character threshold."""

import json
import unittest
from pathlib import Path

from rasid_ai.errors import ServiceError
from rasid_ai.response_contract import ResponseContract
from rasid_ai.short_ocr import short_ocr_response


ROOT = Path(__file__).resolve().parents[1]


class ShortOcrTests(unittest.TestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.expected = json.loads(
            (ROOT / "stub-responses/empty-ocr.json").read_text(
                encoding="utf-8"
            )
        )

    def test_empty_text_matches_existing_fixture(self):
        result = short_ocr_response("", contract=self.contract)
        self.assertEqual(result, self.expected)

    def test_whitespace_does_not_count_toward_threshold(self):
        for text in (" \n\t\r", "ا ب\nج\tد", "\u00a0ا\u00a0"):
            with self.subTest(text=text):
                result = short_ocr_response(
                    text, contract=self.contract
                )
                self.assertEqual(result, self.expected)

    def test_exactly_five_characters_continue_analysis(self):
        for text in ("abcde", "مرحبا", "ا ب ج د ه"):
            with self.subTest(text=text):
                self.assertIsNone(short_ocr_response(
                    text, contract=self.contract
                ))

    def test_unicode_code_points_are_counted(self):
        self.assertEqual(
            short_ocr_response("😀😀😀😀", contract=self.contract),
            self.expected,
        )
        self.assertIsNone(short_ocr_response(
            "😀😀😀😀😀", contract=self.contract
        ))

    def test_late_characters_are_counted_before_output_trimming(self):
        self.assertIsNone(short_ocr_response(
            " " * 20000 + "abcde",
            contract=self.contract,
        ))

    def test_result_mutation_does_not_affect_later_calls(self):
        first = short_ocr_response("", contract=self.contract)
        first["extracted"]["claims"].append("Changed")
        first["agents"]["messageAnalyzer"] = "Succeeded"

        second = short_ocr_response("", contract=self.contract)
        self.assertEqual(second, self.expected)

    def test_invalid_ocr_output_has_established_error(self):
        for text in (None, 42, b"text", []):
            with self.subTest(kind=type(text).__name__):
                with self.assertRaises(ServiceError) as caught:
                    short_ocr_response(text, contract=self.contract)

                self.assertEqual(
                    caught.exception.code, "image_unsupported"
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
