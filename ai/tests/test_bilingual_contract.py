"""Validate the proposed bilingual measurement contract."""

import copy
import json
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "drafts" / "1.1.0-draft"
CONTRACT = yaml.safe_load((DRAFT / "openapi.yaml").read_text(encoding="utf-8"))
URI = "urn:rasid:bilingual-draft"
REGISTRY = Registry().with_resource(
    URI, Resource.from_contents(CONTRACT, default_specification=DRAFT202012)
)


def validator(name):
    return Draft202012Validator(
        {"$ref": f"{URI}#/components/schemas/{name}"},
        registry=REGISTRY,
        format_checker=FormatChecker(),
    )


class BilingualDraftTests(unittest.TestCase):
    def test_document_is_valid_and_separate(self):
        validate(CONTRACT)
        current = yaml.safe_load((ROOT / "openapi.yaml").read_text(encoding="utf-8"))
        self.assertEqual(current["info"]["version"], "1.0.0")
        self.assertEqual(CONTRACT["info"]["version"], "1.1.0-draft")
        self.assertEqual(current["paths"], CONTRACT["paths"])

    def test_all_draft_fixtures(self):
        files = list((DRAFT / "stub-responses").glob("*.json"))
        self.assertEqual(len(files), 16)
        for path in files:
            with self.subTest(fixture=path.name):
                payload = json.loads(path.read_text(encoding="utf-8"))
                schema = (
                    "Error" if "code" in payload
                    else "ImageResult" if path.stem == "empty-ocr"
                    else "TextLinkResult"
                )
                validator(schema).validate(payload)

    def test_both_languages_and_independent_limits(self):
        payload = json.loads(
            (DRAFT / "stub-responses" / "safe.json").read_text(encoding="utf-8")
        )
        check = validator("TextLinkResult")
        for language in ("ar", "en"):
            with self.subTest(language=language):
                missing = copy.deepcopy(payload)
                del missing["summary"][language]
                self.assertFalse(check.is_valid(missing))

                empty = copy.deepcopy(payload)
                empty["summary"][language] = ""
                self.assertFalse(check.is_valid(empty))

                boundary = copy.deepcopy(payload)
                boundary["summary"][language] = "x" * 280
                self.assertTrue(check.is_valid(boundary))
                boundary["summary"][language] += "x"
                self.assertFalse(check.is_valid(boundary))

    def test_paired_reasons_and_limits(self):
        payload = json.loads(
            (DRAFT / "stub-responses" / "safe.json").read_text(encoding="utf-8")
        )
        check = validator("TextLinkResult")
        payload["reasons"] = [{"ar": "سبب توضيحي", "en": "Example reason"}]
        self.assertTrue(check.is_valid(payload))

        missing = copy.deepcopy(payload)
        del missing["reasons"][0]["en"]
        self.assertFalse(check.is_valid(missing))

        for language in ("ar", "en"):
            with self.subTest(language=language):
                boundary = copy.deepcopy(payload)
                boundary["reasons"][0][language] = "x" * 160
                self.assertTrue(check.is_valid(boundary))
                boundary["reasons"][0][language] += "x"
                self.assertFalse(check.is_valid(boundary))

        payload["reasons"] *= 6
        self.assertFalse(check.is_valid(payload))


if __name__ == "__main__":
    unittest.main(verbosity=2)
