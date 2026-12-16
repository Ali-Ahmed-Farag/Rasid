"""Exercise current contract input and Unicode boundaries."""

import copy
import unittest

from test_contract import (
    CONTRACT,
    component_validator,
    fixture,
    validator_for,
)


class ContractBoundaryTests(unittest.TestCase):
    def test_text_request_boundaries(self):
        schema = CONTRACT["paths"]["/v1/analyze/text"]["post"][
            "requestBody"
        ]["content"]["application/json"]["schema"]
        check = validator_for(schema)

        for content, expected in [
            ("", False),
            ("   ", False),
            ("\n\t", False),
            ("x", True),
            ("\U0001f600" * 4000, True),
            ("\U0001f600" * 4001, False),
        ]:
            with self.subTest(length=len(content), expected=expected):
                self.assertEqual(
                    check.is_valid({"content": content}), expected
                )
        self.assertFalse(check.is_valid({}))

    def test_link_request_policy_and_length(self):
        schema = CONTRACT["paths"]["/v1/analyze/link"]["post"][
            "requestBody"
        ]["content"]["application/json"]["schema"]
        check = validator_for(schema)
        prefix = "https://example.org/"

        for url, expected in [
            ("https://example.org/", True),
            ("http://example.org/", True),
            ("ftp://example.org/", False),
            ("https://name:password@example.org/", False),
            ("https://example.org/a b", False),
            ("", False),
            (prefix + "a" * (2048 - len(prefix)), True),
            (prefix + "a" * (2049 - len(prefix)), False),
        ]:
            with self.subTest(url_length=len(url), expected=expected):
                self.assertEqual(check.is_valid({"url": url}), expected)

    def test_summary_and_reason_unicode_limits(self):
        check = component_validator("TextLinkResult")
        for field, limit in (("summary", 280), ("reasons", 160)):
            for character in ("س", "\U0001f600"):
                with self.subTest(field=field, character=character):
                    payload = fixture("safe")
                    text = character * limit
                    payload[field] = text if field == "summary" else [text]
                    self.assertTrue(check.is_valid(payload))

                    text += character
                    payload[field] = text if field == "summary" else [text]
                    self.assertFalse(check.is_valid(payload))

    def test_result_list_limits(self):
        check = component_validator("TextLinkResult")
        cases = [
            ("reasons", 5, "Example reason"),
            (
                "sources",
                8,
                {"type": "ModelAnalysis", "title": "Example", "url": None},
            ),
        ]
        for field, limit, item in cases:
            with self.subTest(field=field):
                payload = fixture("safe")
                payload[field] = [copy.deepcopy(item) for _ in range(limit)]
                self.assertTrue(check.is_valid(payload))
                payload[field].append(copy.deepcopy(item))
                self.assertFalse(check.is_valid(payload))

    def test_extracted_list_limits(self):
        check = component_validator("TextLinkResult")
        limits = {"claims": 5, "links": 5, "phones": 5, "entities": 10}

        for field, limit in limits.items():
            with self.subTest(field=field):
                payload = fixture("safe")
                items = [
                    f"https://example.org/{index}"
                    if field == "links" else f"fictional-{index}"
                    for index in range(limit + 1)
                ]
                payload["extracted"][field] = items[:limit]
                self.assertTrue(check.is_valid(payload))
                payload["extracted"][field] = items
                self.assertFalse(check.is_valid(payload))

    def test_image_ocr_unicode_limit_and_type(self):
        check = component_validator("ImageResult")
        payload = fixture("empty-ocr")
        payload["ocrText"] = "\U0001f600" * 20000
        self.assertTrue(check.is_valid(payload))

        payload["ocrText"] += "\U0001f600"
        self.assertFalse(check.is_valid(payload))

        payload["ocrText"] = None
        self.assertFalse(check.is_valid(payload))

    def test_duplicate_extracted_links_are_rejected(self):
        payload = fixture("safe")
        payload["extracted"]["links"] = [
            "https://example.org/",
            "https://example.org/",
        ]
        self.assertFalse(
            component_validator("TextLinkResult").is_valid(payload)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
