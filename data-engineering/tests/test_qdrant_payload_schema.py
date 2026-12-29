"""DE-T-060 Unit 1: structural tests for the DE-owned Qdrant payload schema.

These tests use only the standard library. They intentionally do not depend
on a JSON Schema validator package, and they do not invent contract details
beyond the approved Decision Freeze, such as URL policy, date/version
patterns, the generic UserReports title text, or any UUID namespace.

The schema implements C-DE-14, which Data Science has approved as a shared
contract; the Data Science Independent Artifact Review of the published
artifacts remains pending, and X-12 remains open. In particular, the
three-value non-null category enum assertion and the
additionalProperties:false assertion encode part of the approved structural
Decision Freeze.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

SCHEMA_PATH = (
    Path(__file__).resolve().parents[1]
    / "contracts"
    / "qdrant"
    / "payload-schema.json"
)

EXPECTED_FIELDS = {
    "sourceType",
    "title",
    "url",
    "text",
    "category",
    "sourceName",
    "license",
    "datasetVersion",
    "ingestedAt",
}

EXPECTED_SOURCE_TYPES = {
    "ThreatFeed",
    "FactCheck",
    "KnowledgeBase",
    "UserReports",
    "ModelAnalysis",
}

EXPECTED_CATEGORIES = {"Scam", "Misinformation", "Normal"}


def _walk(value):
    yield value
    if isinstance(value, dict):
        for item in value.values():
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)


class QdrantPayloadSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    def test_schema_file_is_valid_json_object(self) -> None:
        self.assertIsInstance(self.schema, dict)

    def test_draft_2020_12_dialect_is_declared(self) -> None:
        self.assertEqual(
            self.schema.get("$schema"),
            "https://json-schema.org/draft/2020-12/schema",
        )

    def test_exactly_the_nine_required_fields_are_declared(self) -> None:
        self.assertEqual(set(self.schema.get("required", [])), EXPECTED_FIELDS)
        self.assertEqual(set(self.schema.get("properties", {})), EXPECTED_FIELDS)
        self.assertIs(self.schema.get("additionalProperties"), False)

    def test_no_external_schema_references(self) -> None:
        reference_keys = {"$ref", "$dynamicRef", "$recursiveRef"}
        for node in _walk(self.schema):
            if isinstance(node, dict):
                for key in reference_keys.intersection(node):
                    reference = node[key]
                    self.assertIsInstance(reference, str)
                    self.assertTrue(
                        reference.startswith("#"),
                        f"external reference values are unsupported: {reference!r}",
                    )

    def test_source_types_are_closed_to_the_five_decision_values(self) -> None:
        source_type = self.schema["properties"]["sourceType"]
        self.assertEqual(source_type.get("type"), "string")
        self.assertEqual(set(source_type.get("enum", [])), EXPECTED_SOURCE_TYPES)
        self.assertEqual(len(source_type.get("enum", [])), 5)

    def test_no_evidence_id_field(self) -> None:
        self.assertNotIn("evidenceId", self.schema.get("properties", {}))
        self.assertNotIn("evidenceId", self.schema.get("required", []))

    def test_url_is_nullable_string_and_other_core_fields_are_strings(self) -> None:
        properties = self.schema["properties"]
        self.assertEqual(set(properties["url"].get("type", [])), {"string", "null"})
        for field in (
            "title",
            "text",
            "sourceName",
            "license",
            "datasetVersion",
            "ingestedAt",
        ):
            with self.subTest(field=field):
                self.assertEqual(properties[field].get("type"), "string")

    def test_category_enum_is_not_expanded(self) -> None:
        category = self.schema["properties"]["category"]
        self.assertEqual(category.get("type"), "string")
        self.assertEqual(set(category.get("enum", [])), EXPECTED_CATEGORIES)
        self.assertNotIn("Unsure", category.get("enum", []))
        self.assertNotIn(None, category.get("enum", []))

    def test_patterns_reject_trailing_newline_under_search_semantics(self) -> None:
        global_properties = self.schema["allOf"][0]["properties"]

        dataset_version_pattern = global_properties["datasetVersion"]["pattern"]
        self.assertIsNone(re.search(dataset_version_pattern, "a\n"))
        self.assertIsNotNone(re.search(dataset_version_pattern, "a"))

        ingested_at_pattern = global_properties["ingestedAt"]["pattern"]
        self.assertIsNone(re.search(ingested_at_pattern, "2026-12-26T00:00:00Z\n"))
        self.assertIsNotNone(re.search(ingested_at_pattern, "2026-12-26T00:00:00Z"))

        title_pattern = global_properties["title"]["pattern"]
        for value in ("", "   ", "\u00a0"):
            with self.subTest(title=repr(value)):
                self.assertIsNone(re.search(title_pattern, value))
        self.assertIsNotNone(re.search(title_pattern, "  padded  "))

        url_pattern = global_properties["url"]["pattern"]
        for value in (
            "ftp://example.org/a",
            "FTP://example.org/a",
            "https://user@example.org/a",
            "https://example.org/a b",
            "https://example.org/a\u00a0b",
            "https://example.org/a\u2028b",
        ):
            with self.subTest(url=value):
                self.assertIsNone(re.search(url_pattern, value))
        for value in ("https://example.org/a", "https://example.org/path@segment"):
            with self.subTest(url=value):
                self.assertIsNotNone(re.search(url_pattern, value))

    def test_url_pattern_accepts_only_http_and_https_schemes(self) -> None:
        global_properties = self.schema["allOf"][0]["properties"]
        url_pattern = global_properties["url"]["pattern"]

        for value in (
            "javascript:alert(1)",
            "file:///etc/passwd",
            "example.com/path",
        ):
            with self.subTest(rejected=value):
                self.assertIsNone(re.search(url_pattern, value))

        for value in (
            "http://example.org/a",
            "https://example.org/a",
            "HTTP://example.org/a",
        ):
            with self.subTest(accepted=value):
                self.assertIsNotNone(re.search(url_pattern, value))

        self.assertIn("null", self.schema["properties"]["url"]["type"])

    def test_no_invented_format_or_pattern_constraints(self) -> None:
        for field, subschema in self.schema["properties"].items():
            with self.subTest(field=field):
                self.assertNotIn("format", subschema)
                self.assertNotIn("pattern", subschema)


if __name__ == "__main__":
    unittest.main()
