"""Verify runtime validation against existing independent fixtures."""

import tempfile
import unittest
from pathlib import Path

from rasid_ai.errors import ServiceError
from rasid_ai.response_contract import ResponseContract
from test_contract import AI_ROOT, fixture


class ResponseContractTests(unittest.TestCase):
    def setUp(self):
        self.contract = ResponseContract(AI_ROOT / "openapi.yaml")

    def assert_rejected(self, payload, input_type="text"):
        with self.assertRaises(ServiceError) as caught:
            self.contract.validate(payload, input_type=input_type)
        self.assertEqual(caught.exception.code, "internal_error")
        self.assertIsNone(caught.exception.__context__)

    def test_existing_success_fixtures_pass(self):
        for name in ("safe", "suspicious", "dangerous", "unsure", "failed-agent"):
            for input_type in ("text", "link"):
                with self.subTest(name=name, input_type=input_type):
                    self.assertEqual(
                        self.contract.validate(
                            fixture(name), input_type=input_type
                        ),
                        fixture(name),
                    )

    def test_ocr_is_route_specific(self):
        image = fixture("empty-ocr")
        self.contract.validate(image, input_type="image")
        self.assert_rejected(image, "text")
        self.assert_rejected(image, "link")
        self.assert_rejected(fixture("safe"), "image")

    def test_missing_fields_and_nonfinal_agents_are_rejected(self):
        payload = fixture("safe")
        del payload["summary"]
        self.assert_rejected(payload)

        for status in ("Pending", "Running", "fictional-invalid"):
            payload = fixture("safe")
            payload["agents"]["messageAnalyzer"] = status
            self.assert_rejected(payload)

    def test_nonfinite_confidence_is_rejected(self):
        for confidence in (float("nan"), float("inf"), -float("inf")):
            payload = fixture("safe")
            payload["confidence"] = confidence
            self.assert_rejected(payload)

    def test_validation_returns_an_independent_copy(self):
        original = fixture("safe")
        result = self.contract.validate(original, input_type="text")
        result["extracted"]["claims"].append("fictional-detached-claim")
        self.assertNotEqual(result["extracted"], original["extracted"])

    def test_draft_and_missing_contracts_are_rejected(self):
        for path in (
            AI_ROOT / "drafts/1.1.0-draft/openapi.yaml",
            AI_ROOT / "fictional-missing-contract.yaml",
        ):
            with self.subTest(path=path.name):
                with self.assertRaises(ServiceError) as caught:
                    ResponseContract(path)
                self.assertEqual(caught.exception.code, "internal_error")

    def test_malformed_contract_and_unknown_input_type_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "contract.yaml"
            path.write_text("info: [", encoding="utf-8")
            with self.assertRaises(ServiceError):
                ResponseContract(path)
        self.assert_rejected(fixture("safe"), "fictional-unknown")


if __name__ == "__main__":
    unittest.main(verbosity=2)
