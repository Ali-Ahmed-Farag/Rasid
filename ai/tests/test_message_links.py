"""Check local link collection and removal using fictional URLs only."""

import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.message_links import extract_message_links, redact_message_links


class MessageLinkTests(unittest.TestCase):
    def test_normalization_preserves_local_path_and_query(self):
        text = "See HTTPS://User:Pass@Example.ORG/path?key=Fictional#part now"
        self.assertEqual(extract_message_links(text), [
            "https://example.org/path?key=Fictional"
        ])
        self.assertEqual(redact_message_links(text), "See   now")

    def test_all_urls_are_removed_even_beyond_five_output_links(self):
        links = [
            f"https://example.org/{i}?key=Fictional" for i in range(8)
        ]
        text = " ".join(links)
        self.assertEqual(extract_message_links(text), links[:5])
        self.assertFalse(redact_message_links(text).strip())

    def test_deduplication_preserves_first_appearance(self):
        text = (
            "https://EXAMPLE.org/a#one "
            "https://example.org/a#two https://example.org/b"
        )
        self.assertEqual(extract_message_links(text), [
            "https://example.org/a", "https://example.org/b"
        ])

    def test_plain_message_is_preserved(self):
        text = "Fictional ordinary message."
        self.assertEqual(extract_message_links(text), [])
        self.assertEqual(redact_message_links(text), text)

    def test_malformed_candidate_fails_without_echo(self):
        with self.assertRaises(ServiceError) as caught:
            extract_message_links(
                "https://example.org:bad/FICTIONAL_PRIVATE"
            )
        self.assertEqual(str(caught.exception), "internal_error")
        self.assertIsNone(caught.exception.__context__)

    def test_delimiters_and_case_preserve_current_token_rules(self):
        text = '<HTTPS://Example.ORG/a> "http://example.org/b"'
        self.assertEqual(extract_message_links(text), [
            "https://example.org/a", "http://example.org/b"
        ])
        self.assertNotIn(
            "example.org", redact_message_links(text).lower()
        )

    def test_nonstring_inputs_are_rejected(self):
        for function in (extract_message_links, redact_message_links):
            with self.subTest(function=function.__name__):
                with self.assertRaises(ServiceError):
                    function(None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
