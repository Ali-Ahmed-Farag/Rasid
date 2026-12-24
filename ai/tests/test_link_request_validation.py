"""Verify URL request validation without network access."""

import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.request_validation import validate_link_request


class LinkRequestValidationTests(unittest.TestCase):

    def test_valid_urls(self):
        for url in (
            "https://example.org",
            "http://example.org/path",
            "HTTPS://Example.ORG/path?q=test#fragment",
            "https://example.org:443/path",
            "https://example.org/%D8%B9",
        ):
            with self.subTest(url=url):
                self.assertEqual(
                    validate_link_request({"url": url}), url
                )

    def test_invalid_urls(self):
        for url in (
            "",
            "example.org",
            "ftp://example.org",
            "https://",
            "https://user:secret@example.org",
            "https://example.org/a b",
            "https://example.org/\n",
            "https://example.org\\path",
            "https://example.org:invalid",
            "https://example.org/\ud800",
        ):
            with self.subTest(url=url):
                with self.assertRaises(ServiceError) as caught:
                    validate_link_request({"url": url})
                self.assertEqual(
                    caught.exception.code, "validation_error"
                )

    def test_invalid_payloads(self):
        for payload in (
            None, [], "", {}, {"url": None}, {"url": 123},
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(ServiceError) as caught:
                    validate_link_request(payload)
                self.assertEqual(
                    caught.exception.code, "validation_error"
                )

    def test_length_boundary(self):
        prefix = "https://example.org/"
        url = prefix + "a" * (2048 - len(prefix))

        self.assertEqual(
            validate_link_request({"url": url}), url
        )

        with self.assertRaises(ServiceError):
            validate_link_request({"url": url + "a"})

    def test_additional_fields_are_ignored(self):
        url = "https://example.org"
        self.assertEqual(
            validate_link_request({
                "url": url,
                "extra": "synthetic",
            }),
            url,
        )
