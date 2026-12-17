"""Test link ordering and feed URL minimization without network access."""

import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.link_selection import normalize_feed_url, select_links


class LinkSelectionTests(unittest.TestCase):
    def test_input_link_is_first_and_total_is_three(self):
        result = select_links(
            input_url="https://input.example/start",
            extracted_links=[
                f"https://example.org/{index}" for index in range(5)
            ],
        )
        self.assertEqual(result, [
            "https://input.example/start",
            "https://example.org/0",
            "https://example.org/1",
        ])

    def test_duplicates_do_not_consume_link_slots(self):
        result = select_links(
            input_url="HTTPS://Example.ORG/a#first",
            extracted_links=[
                "https://example.org/a#duplicate",
                "https://example.org/b",
                "https://example.org/c",
                "https://example.org/d",
            ],
        )
        self.assertEqual(result, [
            "https://example.org/a",
            "https://example.org/b",
            "https://example.org/c",
        ])

    def test_no_links_returns_empty_selection(self):
        self.assertEqual(
            select_links(input_url=None, extracted_links=[]), []
        )

    def test_without_input_extraction_order_is_preserved(self):
        links = ["https://b.example/", "https://a.example/"]
        self.assertEqual(
            select_links(input_url=None, extracted_links=links), links
        )

    def test_input_credentials_are_rejected(self):
        with self.assertRaises(ServiceError):
            select_links(
                input_url="https://user:secret@example.org/",
                extracted_links=[],
            )

    def test_selected_url_preserves_query_but_feed_indicator_does_not(self):
        selected = select_links(
            input_url="https://Example.ORG/path?fictional=private#part",
            extracted_links=[],
        )
        self.assertEqual(
            selected, ["https://example.org/path?fictional=private"]
        )
        self.assertEqual(
            normalize_feed_url(selected[0]), "https://example.org/path"
        )

    def test_feed_indicator_removes_credentials_and_fragment(self):
        self.assertEqual(
            normalize_feed_url(
                "HTTPS://user:secret@Example.ORG/path?q=private#part"
            ),
            "https://example.org/path",
        )

    def test_invalid_links_fail_without_echoing_content(self):
        for value in ("file:///fictional", "fictional-private-sentinel", None):
            with self.subTest(value=value):
                with self.assertRaises(ServiceError) as caught:
                    normalize_feed_url(value)
                self.assertEqual(str(caught.exception), "internal_error")


if __name__ == "__main__":
    unittest.main(verbosity=2)
