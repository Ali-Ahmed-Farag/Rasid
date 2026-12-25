"""Verify text request validation and Unicode boundaries."""

import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.request_validation import validate_text_request


class TextRequestTests(unittest.TestCase):

    def test_valid_multilingual_content(self):
        for content in (
            "Hello world",
            "رسالة باللغة العربية",
            "Hello مرحبا",
            "Test 😀",
            "  preserved text  ",
        ):
            with self.subTest(content=content):
                self.assertEqual(
                    validate_text_request({"content": content}),
                    content,
                )

    def test_valid_length_boundaries(self):
        for content in ("a", "ع" * 4000, "😀" * 4000):
            self.assertEqual(
                validate_text_request({"content": content}),
                content,
            )

    def test_invalid_length(self):
        for content in ("", "a" * 4001, "😀" * 4001):
            with self.assertRaises(ServiceError) as caught:
                validate_text_request({"content": content})
            self.assertEqual(caught.exception.code, "validation_error")

    def test_whitespace_only(self):
        for content in (" ", "\n\t", "\u00a0"):
            with self.assertRaises(ServiceError):
                validate_text_request({"content": content})

    def test_invalid_payload_types(self):
        for payload in (None, [], True, 123, "text"):
            with self.assertRaises(ServiceError):
                validate_text_request(payload)

    def test_missing_content(self):
        with self.assertRaises(ServiceError):
            validate_text_request({})

    def test_invalid_content_types(self):
        for content in (None, 123, True, [], {}):
            with self.assertRaises(ServiceError):
                validate_text_request({"content": content})

    def test_invalid_unicode(self):
        with self.assertRaises(ServiceError):
            validate_text_request({"content": "\ud800"})

    def test_additional_fields_follow_current_schema(self):
        self.assertEqual(
            validate_text_request({
                "content": "Synthetic text",
                "extra": "ignored",
            }),
            "Synthetic text",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
