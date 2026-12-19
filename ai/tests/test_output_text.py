"""Check display formatting and runtime response integration."""

import json
import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.output_text import validate_display_text
from rasid_ai.response_contract import ResponseContract
from test_contract import AI_ROOT, fixture


class OutputTextTests(unittest.TestCase):
    def test_plain_text_and_unicode_are_preserved(self):
        for value in ("Fictional plain explanation.", "ده نص عربي بسيط."):
            validate_display_text(value)

    def test_fictional_ux_example_displays_reasons_and_source(self):
        path = AI_ROOT / "tests" / "fixtures" / "ux" / "suspicious-with-source.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        contract = ResponseContract(AI_ROOT / "openapi.yaml")
        result = contract.validate(payload, input_type="text")
        self.assertEqual(result["verdict"], "Suspicious")
        self.assertEqual(len(result["reasons"]), 2)
        for text in [result["summary"], *result["reasons"]]:
            self.assertRegex(text, r"[\u0621-\u064a]")
        self.assertEqual(result["sources"], [{
            "type": "KnowledgeBase",
            "title": "دليل توعية وهمي لعرض الشاشة",
            "url": None,
        }])

    def test_common_markup_and_explicit_urls_are_rejected(self):
        for value in (
            "**bold**", "_italic_", "`code`", "~~deleted~~",
            "<b>HTML</b>", "[title](https://example.org)",
            "# Heading", "- List item", "1. List item",
            "Visit https://example.org", "Visit www.example.org",
            "fictional\x00sentinel",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ServiceError):
                    validate_display_text(value)

    def test_invalid_text_values_are_rejected(self):
        for value in ("", "   ", None, 42):
            with self.subTest(value=value):
                with self.assertRaises(ServiceError):
                    validate_display_text(value)

    def test_runtime_summary_and_reasons_are_checked(self):
        contract = ResponseContract(AI_ROOT / "openapi.yaml")
        for field, value in (
            ("summary", "**fictional summary**"),
            ("reasons", ["https://example.org"]),
        ):
            with self.subTest(field=field):
                payload = fixture("safe")
                payload[field] = value
                with self.assertRaises(ServiceError):
                    contract.validate(payload, input_type="text")

    def test_source_titles_are_checked(self):
        contract = ResponseContract(AI_ROOT / "openapi.yaml")
        with self.assertRaises(ServiceError):
            contract.validate_source({
                "type": "KnowledgeBase",
                "title": "<b>Fictional source</b>",
                "url": None,
            })

    def test_format_errors_do_not_echo_content(self):
        sentinel = "<fictional-private-sentinel>"
        with self.assertRaises(ServiceError) as caught:
            validate_display_text(sentinel)
        self.assertEqual(str(caught.exception), "internal_error")


if __name__ == "__main__":
    unittest.main(verbosity=2)
