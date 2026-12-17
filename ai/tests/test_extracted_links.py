"""Verify contractual normalization without network requests."""

import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.extracted_links import normalize_links
from test_contract import component_validator


class ExtractedLinkTests(unittest.TestCase):
    def test_scheme_host_credentials_and_fragment(self):
        self.assertEqual(
            normalize_links(["HTTPS://user:secret@Example.COM/path?Q=Value#part"]),
            ["https://example.com/path?Q=Value"],
        )

    def test_deduplication_preserves_first_appearance(self):
        self.assertEqual(
            normalize_links([
                "https://Example.COM/a#one",
                "https://example.com/b",
                "https://example.com/a#two",
            ]),
            ["https://example.com/a", "https://example.com/b"],
        )

    def test_limit_is_applied_after_deduplication(self):
        links = [f"https://example.com/{index}" for index in range(7)]
        self.assertEqual(normalize_links([links[0]] + links), links[:5])

    def test_invalid_links_are_rejected(self):
        for value in (
            "file:///fictional", "/relative", "https://",
            "https://example.com:bad/", "https://example.com:/",
            "https://example.com/a\n", "https://example.com\\path",
            None,
        ):
            with self.subTest(value=value):
                with self.assertRaises(ServiceError):
                    normalize_links([value])

    def test_ipv6_and_port_are_preserved(self):
        self.assertEqual(
            normalize_links(["https://[2001:db8::1]:8443/a?q=x#part"]),
            ["https://[2001:db8::1]:8443/a?q=x"],
        )

    def test_outputs_match_current_link_schema(self):
        check = component_validator("HttpUrl")
        for link in normalize_links([
            "https://Example.COM/a?x=1#part",
            "http://example.org/",
        ]):
            check.validate(link)


if __name__ == "__main__":
    unittest.main(verbosity=2)
