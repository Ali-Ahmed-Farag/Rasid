"""Verify response assembly against the current response contract."""

import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.response_assembler import assemble_response
from rasid_ai.response_contract import ResponseContract
from test_contract import AI_ROOT, component_validator, fixture


class ResponseAssemblerTests(unittest.TestCase):
    def setUp(self):
        self.contract = ResponseContract(AI_ROOT / "openapi.yaml")

    def assemble(self, fields, **options):
        arguments = dict(
            input_type="text", retrieved_evidence=[], selected_indices=[]
        )
        arguments.update(options)
        return assemble_response(self.contract, fields, **arguments)

    def test_sources_are_rebuilt_from_evidence_not_analysis_fields(self):
        fields = fixture("safe")
        fields["sources"] = [{
            "type": "KnowledgeBase", "title": "Unretrieved",
            "url": "https://example.org/unretrieved",
        }]
        fields["fictional_private_field"] = "must-not-be-returned"
        evidence = [{
            "type": "KnowledgeBase", "title": "Retrieved fixture", "url": None,
        }]
        result = self.assemble(
            fields, retrieved_evidence=evidence, selected_indices=[0]
        )
        self.assertEqual(result["sources"], evidence)
        self.assertNotIn("fictional_private_field", result)
        component_validator("TextLinkResult").validate(result)

    def test_lists_are_trimmed_and_links_normalized(self):
        fields = fixture("safe")
        fields["reasons"] = ["Fictional reason"] * 7
        fields["extracted"] = {
            "claims": ["Fictional claim"] * 7,
            "phones": ["Fictional local fixture"] * 7,
            "entities": ["Fictional entity"] * 12,
            "links": [
                f"https://Example.COM/{index}#part" for index in range(7)
            ],
        }
        result = self.assemble(fields)
        self.assertEqual(len(result["reasons"]), 5)
        for name in ("claims", "phones", "links"):
            self.assertEqual(len(result["extracted"][name]), 5)
        self.assertEqual(len(result["extracted"]["entities"]), 10)
        self.assertEqual(
            result["extracted"]["links"][0], "https://example.com/0"
        )

    def test_long_summary_is_rejected_without_silent_truncation(self):
        fields = fixture("safe")
        fields["summary"] = "x" * 281
        with self.assertRaises(ServiceError):
            self.assemble(fields)

    def test_image_ocr_is_capped_but_text_ocr_is_rejected(self):
        fields = fixture("empty-ocr")
        fields["ocrText"] = "x" * 20001
        result = self.assemble(fields, input_type="image")
        self.assertEqual(len(result["ocrText"]), 20000)
        component_validator("ImageResult").validate(result)
        with self.assertRaises(ServiceError):
            self.assemble(fields, input_type="text")

    def test_assembly_does_not_mutate_input(self):
        fields = fixture("safe")
        original_links = list(fields["extracted"]["links"])
        result = self.assemble(fields)
        result["extracted"]["links"].append("https://example.org/changed")
        self.assertEqual(fields["extracted"]["links"], original_links)

    def test_incomplete_agents_and_invalid_confidence_fail(self):
        fields = fixture("safe")
        del fields["agents"]["verdictWriter"]
        with self.assertRaises(ServiceError):
            self.assemble(fields)
        fields = fixture("safe")
        fields["confidence"] = True
        with self.assertRaises(ServiceError):
            self.assemble(fields)


if __name__ == "__main__":
    unittest.main(verbosity=2)
