"""Verify inactive bilingual response validation and assembly."""

import copy
import json
import unittest
from pathlib import Path

from rasid_ai.errors import ServiceError
from rasid_ai.response_assembler import assemble_response
from rasid_ai.response_contract import (
    BilingualDraftResponseContract,
    ResponseContract,
)

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "drafts" / "1.1.0-draft"


def fixture(name="safe"):
    return json.loads(
        (DRAFT / "stub-responses" / f"{name}.json")
        .read_text(encoding="utf-8")
    )


class BilingualRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.contract = BilingualDraftResponseContract(
            DRAFT / "openapi.yaml"
        )

    def assert_rejected(self, payload, input_type="text"):
        with self.assertRaises(ServiceError) as caught:
            self.contract.validate(payload, input_type=input_type)
        self.assertEqual(caught.exception.code, "internal_error")
        self.assertIsNone(caught.exception.__context__)

    def test_contract_versions_remain_isolated(self):
        with self.assertRaises(ServiceError):
            ResponseContract(DRAFT / "openapi.yaml")

        with self.assertRaises(ServiceError):
            BilingualDraftResponseContract(ROOT / "openapi.yaml")

    def test_all_success_fixtures(self):
        for name in (
            "safe", "suspicious", "dangerous",
            "unsure", "failed-agent",
        ):
            for input_type in ("text", "link"):
                with self.subTest(name=name, input_type=input_type):
                    payload = fixture(name)
                    self.assertEqual(
                        self.contract.validate(
                            payload, input_type=input_type
                        ),
                        payload,
                    )

        payload = fixture("empty-ocr")
        self.assertEqual(
            self.contract.validate(payload, input_type="image"),
            payload,
        )

    def test_single_language_payload_is_rejected(self):
        payload = fixture()
        payload["summary"] = payload["summary"]["ar"]
        self.assert_rejected(payload)

    def test_current_contract_rejects_bilingual_payload(self):
        current = ResponseContract(ROOT / "openapi.yaml")
        with self.assertRaises(ServiceError):
            current.validate(fixture(), input_type="text")

    def test_missing_empty_and_extra_languages(self):
        invalid_values = (
            {"ar": "Example"},
            {"en": "Example"},
            {"ar": "", "en": "Example"},
            {"ar": "Example", "en": "   "},
            {"ar": "Example", "en": "Example", "fr": "Example"},
            {"ar": None, "en": "Example"},
        )

        for value in invalid_values:
            with self.subTest(value=value):
                payload = fixture()
                payload["summary"] = value
                self.assert_rejected(payload)

                payload = fixture()
                payload["reasons"] = [value]
                self.assert_rejected(payload)

    def test_independent_summary_unicode_limits(self):
        for language in ("ar", "en"):
            payload = fixture()
            payload["summary"][language] = "\U0001f642" * 280
            self.contract.validate(payload, input_type="text")

            payload["summary"][language] += "\U0001f642"
            self.assert_rejected(payload)

    def test_independent_reason_unicode_limits(self):
        for language in ("ar", "en"):
            payload = fixture()
            payload["reasons"] = [
                {"ar": "سبب تجريبي", "en": "Example reason"}
            ]
            payload["reasons"][0][language] = "\U0001f642" * 160
            self.contract.validate(payload, input_type="link")

            payload["reasons"][0][language] += "\U0001f642"
            self.assert_rejected(payload, "link")

    def test_display_formatting_in_both_languages(self):
        for language in ("ar", "en"):
            for value in (
                "**bold**",
                "<b>HTML</b>",
                "https://example.org",
                "www.example.org",
                "# Heading",
                "invalid\x00text",
            ):
                with self.subTest(language=language, value=value):
                    payload = fixture()
                    payload["summary"][language] = value
                    self.assert_rejected(payload)

                    payload = fixture()
                    payload["reasons"] = [
                        {"ar": "سبب تجريبي", "en": "Example reason"}
                    ]
                    payload["reasons"][0][language] = value
                    self.assert_rejected(payload)

    def test_maximum_reason_count(self):
        payload = fixture()
        payload["reasons"] = [
            {"ar": "سبب تجريبي", "en": "Example reason"}
            for _ in range(5)
        ]
        self.contract.validate(payload, input_type="text")

        payload["reasons"].append(
            {"ar": "سبب إضافي", "en": "Additional reason"}
        )
        self.assert_rejected(payload)

    def test_route_specific_ocr_rules(self):
        self.assert_rejected(fixture("empty-ocr"), "text")
        self.assert_rejected(fixture("empty-ocr"), "link")
        self.assert_rejected(fixture(), "image")

    def test_nonfinal_agents_and_invalid_confidence(self):
        payload = fixture()
        payload["agents"]["verdictWriter"] = "Running"
        self.assert_rejected(payload)

        for confidence in (True, -1, 2, float("nan"), float("inf")):
            payload = fixture()
            payload["confidence"] = confidence
            self.assert_rejected(payload)

    def test_validation_returns_detached_explanations(self):
        payload = fixture()
        original = copy.deepcopy(payload)

        result = self.contract.validate(payload, input_type="text")
        result["summary"]["en"] = "Changed"

        self.assertEqual(payload, original)

    def test_assembly_preserves_paired_reasons_and_sources(self):
        payload = fixture()
        payload["reasons"] = [
            {"ar": f"سبب تجريبي {i}", "en": f"Example reason {i}"}
            for i in range(7)
        ]

        evidence = [
            {
                "type": "KnowledgeBase",
                "title": "مصدر تجريبي",
                "url": None,
            },
            {
                "type": "FactCheck",
                "title": "Fictional source",
                "url": "https://example.org/source",
            },
        ]

        original = copy.deepcopy(payload)

        result = assemble_response(
            self.contract,
            payload,
            input_type="text",
            retrieved_evidence=evidence,
            selected_indices=[0, 1],
        )

        self.assertEqual(result["summary"], original["summary"])
        self.assertEqual(result["reasons"], original["reasons"][:5])
        self.assertEqual(result["sources"], evidence)
        self.assertEqual(payload, original)

    def test_invalid_source_title_is_rejected(self):
        payload = fixture()
        payload["sources"] = [{
            "type": "KnowledgeBase",
            "title": "<b>Invalid source</b>",
            "url": None,
        }]
        self.assert_rejected(payload)


if __name__ == "__main__":
    unittest.main(verbosity=2)
