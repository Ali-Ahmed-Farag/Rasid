"""Regression tests for approved public source constraints."""

import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from rasid_ai.response_contract import ResponseContract
from rasid_ai.sources import build_sources


ROOT = Path(__file__).resolve().parents[1]
TITLE = "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها"


class UserReportsContractTests(unittest.TestCase):
    def validators(self):
        for path in (
            ROOT / "openapi.yaml",
            ROOT / "drafts/1.1.0-draft/openapi.yaml",
        ):
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
            uri = "urn:rasid:test:contract"
            resource = Resource.from_contents(
                document, default_specification=DRAFT202012
            )
            registry = Registry().with_resource(uri, resource)
            validator = Draft202012Validator(
                {"$ref": uri + "#/components/schemas/Source"},
                registry=registry,
            )
            yield path, validator

    def test_fixed_title_and_null_url(self):
        source = {"type": "UserReports", "title": TITLE, "url": None}
        for path, validator in self.validators():
            with self.subTest(path=path):
                self.assertTrue(validator.is_valid(source))
                for title in ("", "   ", "private report", "User report"):
                    self.assertFalse(
                        validator.is_valid({**source, "title": title})
                    )
                self.assertFalse(
                    validator.is_valid(
                        {**source, "url": "https://example.org/"}
                    )
                )

    def test_internal_fields_are_rejected(self):
        source = {"type": "UserReports", "title": TITLE, "url": None}
        for path, validator in self.validators():
            for field in ("evidenceId", "reportId", "text", "payload"):
                with self.subTest(path=path, field=field):
                    self.assertFalse(
                        validator.is_valid({**source, field: "private"})
                    )

    def test_title_length_boundaries(self):
        for path, validator in self.validators():
            for length, expected in ((299, True), (300, True), (301, False)):
                with self.subTest(path=path, length=length):
                    source = {
                        "type": "KnowledgeBase",
                        "title": "a" * length,
                        "url": None,
                    }
                    self.assertEqual(validator.is_valid(source), expected)

    def test_assembly_does_not_expose_internal_fields(self):
        contract = ResponseContract(ROOT / "openapi.yaml")
        evidence = [{
            "type": "UserReports",
            "title": "PRIVATE_REPORT_CONTENT",
            "url": None,
            "evidenceId": "internal",
            "reportId": "internal",
            "text": "PRIVATE_REPORT_CONTENT",
        }]
        result = build_sources(contract, evidence, [0])
        self.assertEqual(result, [{
            "type": "UserReports",
            "title": TITLE,
            "url": None,
        }])
        self.assertEqual(evidence[0]["title"], "PRIVATE_REPORT_CONTENT")
