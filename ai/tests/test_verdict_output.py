"""Verify writer output structure without claiming semantic judgment quality."""

import json
import unittest

from rasid_ai.errors import InvalidModelOutput
from rasid_ai.verdict_output import parse_verdict_output


class VerdictOutputTests(unittest.TestCase):
    def setUp(self):
        self.value = {
            "verdict": "Suspicious",
            "category": "Scam",
            "confidence": 0.5,
            "summary": "Fictional summary",
            "reasons": [{
                "text": "Fictional supported reason",
                "evidence_indices": [0],
            }],
        }

    def parse(self, value=None, count=1):
        return parse_verdict_output(
            json.dumps(self.value if value is None else value),
            evidence_count=count,
        )

    def test_valid_draft_detaches_reason_references(self):
        draft = self.parse()
        self.value["reasons"][0]["evidence_indices"].append(1)
        self.assertEqual(draft.reasons[0].evidence_indices, (0,))
        self.assertEqual(draft.confidence, 0.5)
        self.assertEqual(repr(draft), "<VerdictDraft content redacted>")
        self.assertEqual(repr(draft.reasons[0]), "<VerdictReason content redacted>")

    def test_null_category_requires_unsure_and_empty_reasons_are_structurally_valid(self):
        self.value.update(verdict="Unsure", category=None, reasons=[])
        draft = self.parse(count=0)
        self.assertIsNone(draft.category)
        self.assertEqual(draft.reasons, ())
        for verdict in ("Safe", "Suspicious", "Dangerous"):
            with self.assertRaises(InvalidModelOutput):
                self.parse(dict(self.value, verdict=verdict), count=0)

    def test_invalid_enums_and_nonfinite_or_boolean_confidence_fail(self):
        for confidence in (-0.1, 1.1, True, "0.5", float("nan"), float("inf")):
            with self.assertRaises(InvalidModelOutput):
                self.parse(dict(self.value, confidence=confidence))
        for field in ("verdict", "category"):
            with self.assertRaises(InvalidModelOutput):
                self.parse(dict(self.value, **{field: "unknown"}))
        for confidence in (0, 1):
            self.assertEqual(
                self.parse(dict(self.value, confidence=confidence)).confidence,
                confidence,
            )

    def test_unknown_negative_boolean_and_duplicate_references_fail(self):
        for indices in ([1], [-1], [True], ["0"], [], [0, 0]):
            value = dict(self.value, reasons=[{
                "text": "Fictional reason", "evidence_indices": indices,
            }])
            with self.assertRaises(InvalidModelOutput):
                self.parse(value)

    def test_text_limits_count_codepoints_without_truncation(self):
        self.value["summary"] = "😀" * 280
        self.value["reasons"][0]["text"] = "😀" * 160
        self.parse()
        self.value["summary"] += "😀"
        with self.assertRaises(InvalidModelOutput):
            self.parse()
        self.value["summary"] = "Fictional summary"
        self.value["reasons"][0]["text"] += "😀"
        with self.assertRaises(InvalidModelOutput):
            self.parse()

    def test_markup_urls_extra_sources_and_reason_overflow_fail(self):
        for summary in ("<b>text</b>", "**text**", "https://example.org"):
            with self.assertRaises(InvalidModelOutput):
                self.parse(dict(self.value, summary=summary))
        with self.assertRaises(InvalidModelOutput):
            self.parse(dict(self.value, sources=[]))
        with self.assertRaises(InvalidModelOutput):
            self.parse(dict(self.value, reasons=self.value["reasons"] * 6))

    def test_duplicate_keys_non_json_and_nonstandard_constants_fail(self):
        for raw in (
            '{"verdict":"Safe","verdict":"Unsure"}',
            '```json\n{}\n```',
            '{"confidence":NaN}',
            '[]',
        ):
            with self.assertRaises(InvalidModelOutput):
                parse_verdict_output(raw, evidence_count=1)

    def test_errors_do_not_echo_private_content(self):
        with self.assertRaises(InvalidModelOutput) as caught:
            parse_verdict_output("FICTIONAL_PRIVATE_OUTPUT", evidence_count=1)
        self.assertEqual(str(caught.exception), "internal_error")
        self.assertIsNone(caught.exception.__context__)


if __name__ == "__main__":
    unittest.main(verbosity=2)
