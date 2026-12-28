"""DE-T-060 Unit 2: draft Qdrant payload validator tests.

The validator mirrors the local draft schema only. These synthetic tests do
not establish the pending C-DE-14 shared contract, a URL policy, the exact
generic UserReports title, a timestamp format, a dataset-version pattern,
or any UUID namespace.
"""

from __future__ import annotations

import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qdrant.payload import (  # noqa: E402
    REASON_ADDITIONAL_FIELD,
    REASON_INVALID_ENUM,
    REASON_INVALID_TYPE,
    REASON_MISSING_FIELD,
    REASON_NOT_OBJECT,
    REASON_SCHEMA_INVALID,
    REASON_SCHEMA_UNREADABLE,
    REASON_URL_NOT_NULL,
    PayloadSchemaError,
    PayloadValidationError,
    default_schema_path,
    load_payload_schema,
    validate_payload,
)

DATA_ENGINEERING = Path(__file__).resolve().parent.parent
PAYLOAD_MODULE = DATA_ENGINEERING / "qdrant" / "payload.py"


def valid_payload(source_type: str) -> dict:
    urls = {
        "ThreatFeed": "https://example.org/threat-source",
        "FactCheck": "https://example.org/fact-check",
        "KnowledgeBase": "https://example.org/knowledge",
        "UserReports": None,
        "ModelAnalysis": None,
    }
    titles = {
        "ThreatFeed": "Synthetic threat title",
        "FactCheck": "Synthetic fact-check title",
        "KnowledgeBase": "Synthetic knowledge title",
        "UserReports": "Generic report title fixture",
        "ModelAnalysis": "Synthetic model title",
    }
    return {
        "sourceType": source_type,
        "title": titles[source_type],
        "url": urls[source_type],
        "text": "Synthetic payload text fixture.",
        "category": "Scam",
        "sourceName": "Synthetic Source",
        "license": "Synthetic License Fixture",
        "datasetVersion": "synthetic-v1",
        "ingestedAt": "2026-12-26T00:00:00Z",
    }


class ValidPayloadTests(unittest.TestCase):
    def test_each_source_type_fixture_is_accepted(self) -> None:
        for source_type in (
            "ThreatFeed",
            "FactCheck",
            "KnowledgeBase",
            "UserReports",
            "ModelAnalysis",
        ):
            with self.subTest(sourceType=source_type):
                payload = valid_payload(source_type)
                result = validate_payload(payload)
                self.assertEqual(result, payload)

    def test_valid_result_is_detached_copy(self) -> None:
        payload = valid_payload("FactCheck")
        result = validate_payload(payload)

        result["title"] = "Changed after validation"

        self.assertIsNot(result, payload)
        self.assertEqual(payload["title"], "Synthetic fact-check title")


class InvalidPayloadTests(unittest.TestCase):
    def assert_invalid(self, payload, reason: str, field: str | None = None) -> None:
        with self.assertRaises(PayloadValidationError) as caught:
            validate_payload(payload)
        self.assertEqual(caught.exception.reason, reason)
        self.assertEqual(caught.exception.field, field)

    def test_non_object_payload_is_rejected(self) -> None:
        self.assert_invalid(["not", "an", "object"], REASON_NOT_OBJECT)

    def test_missing_fields_are_rejected_with_stable_reason(self) -> None:
        for field in valid_payload("FactCheck"):
            with self.subTest(field=field):
                payload = valid_payload("FactCheck")
                del payload[field]
                self.assert_invalid(payload, REASON_MISSING_FIELD, field)

    def test_additional_fields_are_rejected_with_stable_reason(self) -> None:
        for extra_field in ("evidenceId", "unexpectedField"):
            with self.subTest(field=extra_field):
                payload = valid_payload("FactCheck")
                payload[extra_field] = "synthetic"
                self.assert_invalid(payload, REASON_ADDITIONAL_FIELD, extra_field)

    def test_wrong_types_are_rejected_with_stable_reason(self) -> None:
        cases = (
            ("sourceType", 123),
            ("title", None),
            ("url", 123),
            ("text", ["synthetic"]),
            ("category", None),
            ("sourceName", False),
            ("license", 42),
            ("datasetVersion", 1),
            ("ingestedAt", 20261226),
        )
        for field, value in cases:
            with self.subTest(field=field):
                payload = valid_payload("FactCheck")
                payload[field] = value
                self.assert_invalid(payload, REASON_INVALID_TYPE, field)

    def test_unknown_source_type_is_rejected(self) -> None:
        payload = valid_payload("FactCheck")
        payload["sourceType"] = "UnknownSource"
        self.assert_invalid(payload, REASON_INVALID_ENUM, "sourceType")

    def test_unknown_category_is_rejected_without_expanding_enum(self) -> None:
        for category in ("Unknown", "Unsure"):
            with self.subTest(category=category):
                payload = valid_payload("FactCheck")
                payload["category"] = category
                self.assert_invalid(payload, REASON_INVALID_ENUM, "category")

    def test_url_must_be_null_for_model_analysis_and_user_reports(self) -> None:
        for source_type in ("ModelAnalysis", "UserReports"):
            with self.subTest(sourceType=source_type):
                payload = valid_payload(source_type)
                payload["url"] = "https://example.org/must-not-be-present"
                self.assert_invalid(payload, REASON_URL_NOT_NULL, "url")


class SchemaLoadingTests(unittest.TestCase):
    def test_default_schema_path_is_module_relative_and_loads(self) -> None:
        self.assertEqual(default_schema_path(), PAYLOAD_MODULE.parent.parent / "contracts" / "qdrant" / "payload-schema.json")
        schema = load_payload_schema()
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")

    def test_missing_schema_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing-schema.json"
            with self.assertRaises(PayloadSchemaError) as caught:
                load_payload_schema(missing)
        self.assertEqual(caught.exception.reason, REASON_SCHEMA_UNREADABLE)

    def test_malformed_schema_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "schema.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(PayloadSchemaError) as caught:
                load_payload_schema(path)
        self.assertEqual(caught.exception.reason, REASON_SCHEMA_INVALID)

    def test_unsupported_schema_dialect_fails_closed(self) -> None:
        schema = load_payload_schema()
        schema["$schema"] = "https://example.org/unsupported-dialect"
        with self.assertRaises(PayloadSchemaError) as caught:
            validate_payload(valid_payload("FactCheck"), schema=schema)
        self.assertEqual(caught.exception.reason, REASON_SCHEMA_INVALID)

    def test_schema_shape_deviation_fails_closed(self) -> None:
        schema = copy.deepcopy(load_payload_schema())
        schema["additionalProperties"] = True
        with self.assertRaises(PayloadSchemaError) as caught:
            validate_payload(valid_payload("FactCheck"), schema=schema)
        self.assertEqual(caught.exception.reason, REASON_SCHEMA_INVALID)

    def test_non_serializable_schema_values_fail_closed(self) -> None:
        cases = (
            ("object", object()),
            ("nan", float("nan")),
        )
        for label, value in cases:
            with self.subTest(case=label):
                schema = copy.deepcopy(load_payload_schema())
                schema["extra"] = value
                with self.assertRaises(PayloadSchemaError) as caught:
                    validate_payload(valid_payload("FactCheck"), schema=schema)
                self.assertEqual(caught.exception.reason, REASON_SCHEMA_INVALID)


class BoundaryTests(unittest.TestCase):
    def test_validator_module_has_no_network_or_qdrant_client_imports(self) -> None:
        source = PAYLOAD_MODULE.read_text(encoding="utf-8")
        for forbidden in (
            "import qdrant",
            "from qdrant",
            "import urllib",
            "import requests",
            "import socket",
            "import http.client",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)

    def test_reason_codes_are_stable_strings(self) -> None:
        self.assertEqual(REASON_NOT_OBJECT, "NOT_OBJECT")
        self.assertEqual(REASON_MISSING_FIELD, "MISSING_FIELD")
        self.assertEqual(REASON_ADDITIONAL_FIELD, "ADDITIONAL_FIELD")
        self.assertEqual(REASON_INVALID_TYPE, "INVALID_TYPE")
        self.assertEqual(REASON_INVALID_ENUM, "INVALID_ENUM")
        self.assertEqual(REASON_URL_NOT_NULL, "URL_NOT_NULL")
        self.assertEqual(REASON_SCHEMA_UNREADABLE, "SCHEMA_UNREADABLE")
        self.assertEqual(REASON_SCHEMA_INVALID, "SCHEMA_INVALID")


if __name__ == "__main__":
    unittest.main()
