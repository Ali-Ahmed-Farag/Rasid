"""Test schema loading with fictional schemas, not a DE contract."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from rasid_ai.retrieval_payload import (
    REQUIRED_PAYLOAD_FIELDS,
    RetrievalPayloadContract,
)
from rasid_ai.retrieval_vectors import RetrievalValidationError


class RetrievalPayloadTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "fictional-payload-schema.json"
        # These test types do not establish the pending DE schema.
        self.schema = {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "required": sorted(REQUIRED_PAYLOAD_FIELDS),
            "properties": {
                name: {"type": "string"}
                for name in REQUIRED_PAYLOAD_FIELDS
            },
        }
        self.schema["properties"]["url"] = {"type": ["string", "null"]}
        self.payload = {
            name: "fictional-fixture" for name in REQUIRED_PAYLOAD_FIELDS
        }
        self.payload["url"] = None
        self.write_schema(self.schema)

    def write_schema(self, schema):
        self.path.write_text(json.dumps(schema), encoding="utf-8")

    def test_payload_uses_supplied_schema_and_is_detached(self):
        contract = RetrievalPayloadContract(self.path)
        result = contract.validate(self.payload)
        self.assertEqual(result, self.payload)
        result["title"] = "Changed"
        self.assertEqual(self.payload["title"], "fictional-fixture")

    def test_each_established_field_is_required(self):
        contract = RetrievalPayloadContract(self.path)
        for field in REQUIRED_PAYLOAD_FIELDS:
            with self.subTest(field=field):
                payload = copy.deepcopy(self.payload)
                del payload[field]
                with self.assertRaises(RetrievalValidationError):
                    contract.validate(payload)

    def test_supplied_type_constraints_are_enforced(self):
        contract = RetrievalPayloadContract(self.path)
        self.payload["text"] = ["fictional-invalid-type"]
        with self.assertRaises(RetrievalValidationError):
            contract.validate(self.payload)

    def test_missing_and_malformed_schema_files_fail(self):
        self.path.unlink()
        with self.assertRaises(RetrievalValidationError):
            RetrievalPayloadContract(self.path)
        self.path.write_text("{", encoding="utf-8")
        with self.assertRaises(RetrievalValidationError):
            RetrievalPayloadContract(self.path)

    def test_missing_or_unsupported_dialect_fails(self):
        for schema in (
            {},
            {"$schema": "https://example.org/fictional-unsupported-dialect"},
        ):
            with self.subTest(schema=schema):
                self.write_schema(schema)
                with self.assertRaises(RetrievalValidationError):
                    RetrievalPayloadContract(self.path)

    def test_external_schema_reference_is_rejected(self):
        self.schema["properties"]["title"] = {
            "$ref": "https://example.org/fictional-schema"
        }
        self.write_schema(self.schema)
        with self.assertRaises(RetrievalValidationError):
            RetrievalPayloadContract(self.path)

    def test_failure_message_does_not_echo_payload(self):
        contract = RetrievalPayloadContract(self.path)
        self.payload["text"] = {"fictional-private-sentinel": True}
        with self.assertRaises(RetrievalValidationError) as caught:
            contract.validate(self.payload)
        self.assertEqual(
            str(caught.exception), "Retrieval data validation failed."
        )
        self.assertIsNone(caught.exception.__context__)


if __name__ == "__main__":
    unittest.main(verbosity=2)
