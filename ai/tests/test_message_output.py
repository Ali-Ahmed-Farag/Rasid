"""Verify message-output checks using fictional input only."""

import json
import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.message_output import parse_message_output


class MessageOutputTests(unittest.TestCase):
    def parse(self, payload, text="Fictional claim. Fictional entity."):
        return parse_message_output(
            json.dumps(payload), cleaned_text=text
        )

    def test_extractions_must_appear_in_scrubbed_input(self):
        payload = {
            "claims": ["Fictional claim."],
            "links": [],
            "entities": ["Fictional entity"],
        }
        self.assertEqual(self.parse(payload), payload)

    def test_invented_claim_link_or_entity_is_rejected(self):
        for name in ("claims", "links", "entities"):
            payload = {"claims": [], "links": [], "entities": []}
            payload[name] = ["https://example.org/absent" if name == "links"
                             else "fictional-absent-value"]
            with self.subTest(field=name):
                with self.assertRaises(ServiceError):
                    self.parse(payload)

    def test_links_are_ordered_normalized_and_deduplicated(self):
        first = "HTTPS://Example.COM/a#one"
        duplicate = "https://example.com/a#two"
        second = "https://example.org/b"
        result = self.parse(
            {
                "claims": [],
                "links": [second, duplicate, first],
                "entities": [],
            },
            text=f"See {first} then {duplicate} then {second}",
        )
        self.assertEqual(
            result["links"],
            ["https://example.com/a", "https://example.org/b"],
        )

    def test_phone_or_other_extra_output_fields_are_rejected(self):
        for name in ("phones", "verdict", "userId"):
            payload = {"claims": [], "links": [], "entities": [], name: []}
            with self.subTest(field=name):
                with self.assertRaises(ServiceError):
                    self.parse(payload)

    def test_duplicate_json_keys_and_non_json_wrappers_are_rejected(self):
        for raw in (
            '{"claims":[],"claims":[],"links":[],"entities":[]}',
            '```json\n{"claims":[],"links":[],"entities":[]}\n```',
            '{"claims":NaN,"links":[],"entities":[]}',
        ):
            with self.subTest(raw=raw):
                with self.assertRaises(ServiceError):
                    parse_message_output(raw, cleaned_text="Fictional text")

    def test_list_limits_and_types_are_enforced(self):
        for name, invalid in (
            ("claims", ["Fictional"] * 6),
            ("links", ["https://example.org"] * 6),
            ("entities", ["Fictional"] * 11),
            ("claims", "Fictional"),
            ("claims", [42]),
            ("entities", ["   "]),
        ):
            payload = {"claims": [], "links": [], "entities": []}
            payload[name] = invalid
            with self.subTest(field=name, invalid=invalid):
                with self.assertRaises(ServiceError):
                    self.parse(payload)

    def test_invalid_output_is_not_in_exception(self):
        sentinel = "fictional-private-output-sentinel"
        with self.assertRaises(ServiceError) as caught:
            parse_message_output(sentinel, cleaned_text="Fictional input")
        self.assertEqual(str(caught.exception), "internal_error")
        self.assertIsNone(caught.exception.__context__)


    def test_shortened_host_is_not_a_source_link(self):
        with self.assertRaises(ServiceError):
            self.parse(
                {
                    "claims": [],
                    "links": ["https://alpha.example"],
                    "entities": [],
                },
                text="See https://alpha.example.test/path",
            )

    def test_shortened_path_is_not_a_source_link(self):
        with self.assertRaises(ServiceError):
            self.parse(
                {
                    "claims": [],
                    "links": ["https://alpha.example/path"],
                    "entities": [],
                },
                text="See https://alpha.example/path-long?item=one",
            )

    def test_complete_path_and_query_are_preserved(self):
        link = "https://Alpha.EXAMPLE/path-long?item=One#section"
        result = self.parse(
            {"claims": [], "links": [link], "entities": []},
            text="See " + link,
        )
        self.assertEqual(
            result["links"], ["https://alpha.example/path-long?item=One"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
