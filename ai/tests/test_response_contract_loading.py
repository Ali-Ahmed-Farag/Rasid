"""Reject invalid runtime contracts before response processing."""

import copy
import tempfile
import unittest
from pathlib import Path

import yaml

from rasid_ai.errors import ServiceError
from rasid_ai.response_contract import ResponseContract
from test_contract import CONTRACT


class ResponseContractLoadingTests(unittest.TestCase):
    def assert_loading_fails(self, document):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "contract.yaml"
            path.write_text(yaml.safe_dump(document), encoding="utf-8")
            with self.assertRaises(ServiceError) as caught:
                ResponseContract(path)
            self.assertEqual(caught.exception.code, "internal_error")
            self.assertIsNone(caught.exception.__context__)

    def test_version_alone_is_not_a_usable_contract(self):
        self.assert_loading_fails({"info": {"version": "1.0.0"}})

    def test_missing_source_schema_is_rejected_at_load(self):
        document = copy.deepcopy(CONTRACT)
        del document["components"]["schemas"]["Source"]
        self.assert_loading_fails(document)

    def test_invalid_schema_keyword_value_is_rejected_at_load(self):
        document = copy.deepcopy(CONTRACT)
        document["components"]["schemas"]["Source"]["properties"]["title"][
            "maxLength"
        ] = "fictional-invalid-limit"
        self.assert_loading_fails(document)

    def test_unresolved_schema_reference_is_rejected_at_load(self):
        document = copy.deepcopy(CONTRACT)
        document["components"]["schemas"]["TextLinkResult"] = {
            "$ref": "#/components/schemas/FictionalMissingSchema"
        }
        self.assert_loading_fails(document)


if __name__ == "__main__":
    unittest.main(verbosity=2)
