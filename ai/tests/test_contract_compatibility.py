"""Check nonblank output strings and Backend source-title compatibility."""

import copy
import unittest

from test_contract import component_validator, fixture
from test_bilingual_contract import validator as draft_validator


class ContractCompatibilityTests(unittest.TestCase):
    def contexts(self):
        return (
            ("current", component_validator("TextLinkResult")),
            ("draft", draft_validator("TextLinkResult")),
        )

    def payload(self, variant):
        payload = copy.deepcopy(fixture("safe"))
        if variant == "draft":
            payload["summary"] = {
                "ar": "???? ??????",
                "en": "Example summary",
            }
        return payload

    def test_whitespace_only_summaries_are_rejected(self):
        for variant, check in self.contexts():
            for blank in ("", " ", "\t\r\n", "\u00a0", "\u2003"):
                languages = ("ar", "en") if variant == "draft" else (None,)
                for language in languages:
                    with self.subTest(variant=variant, language=language, blank=repr(blank)):
                        payload = self.payload(variant)
                        if language is None:
                            payload["summary"] = blank
                        else:
                            payload["summary"][language] = blank
                        self.assertFalse(check.is_valid(payload))

    def test_whitespace_only_reasons_are_rejected(self):
        for variant, check in self.contexts():
            for blank in ("", " ", "\t\n", "\u2003"):
                languages = ("ar", "en") if variant == "draft" else (None,)
                for language in languages:
                    with self.subTest(variant=variant, language=language):
                        payload = self.payload(variant)
                        if language is None:
                            payload["reasons"] = [blank]
                        else:
                            reason = {"ar": "??? ??????", "en": "Example reason"}
                            reason[language] = blank
                            payload["reasons"] = [reason]
                        self.assertFalse(check.is_valid(payload))

    def test_whitespace_only_extracted_items_are_rejected(self):
        for variant, check in self.contexts():
            for field in ("claims", "links", "phones", "entities"):
                for blank in ("", " ", "\t\n", "\u2003"):
                    with self.subTest(variant=variant, field=field):
                        payload = self.payload(variant)
                        payload["extracted"][field] = [blank]
                        self.assertFalse(check.is_valid(payload))

    def test_source_title_limit_counts_unicode_code_points(self):
        for variant, check in self.contexts():
            for character in ("x", "?", "\U0001f600"):
                with self.subTest(variant=variant, character=character):
                    payload = self.payload(variant)
                    source = {
                        "type": "ModelAnalysis",
                        "title": character * 300,
                        "url": None,
                    }
                    payload["sources"] = [source]
                    self.assertTrue(check.is_valid(payload))
                    source["title"] += character
                    self.assertFalse(check.is_valid(payload))

    def test_whitespace_only_source_titles_are_rejected(self):
        for variant, check in self.contexts():
            for blank in ("", " ", "\t\n", "\u2003"):
                with self.subTest(variant=variant):
                    payload = self.payload(variant)
                    payload["sources"] = [{
                        "type": "ModelAnalysis",
                        "title": blank,
                        "url": None,
                    }]
                    self.assertFalse(check.is_valid(payload))


if __name__ == "__main__":
    unittest.main(verbosity=2)
