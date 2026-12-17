"""Verify response runtime boundaries and generic failure messages."""

import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.response_contract import ResponseContract
from rasid_ai.sources import build_sources
from test_contract import AI_ROOT, fixture


class ResponseRuntimeBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.contract = ResponseContract(AI_ROOT / "openapi.yaml")

    def test_summary_limit_counts_unicode_code_points(self):
        payload = fixture("safe")
        payload["summary"] = "\U0001f642" * 280
        self.contract.validate(payload, input_type="text")
        payload["summary"] += "\U0001f642"
        with self.assertRaises(ServiceError):
            self.contract.validate(payload, input_type="text")

    def test_reason_limit_counts_unicode_code_points(self):
        payload = fixture("safe")
        payload["reasons"] = ["\U0001f642" * 160]
        self.contract.validate(payload, input_type="link")
        payload["reasons"][0] += "\U0001f642"
        with self.assertRaises(ServiceError):
            self.contract.validate(payload, input_type="link")

    def test_source_url_and_title_boundaries(self):
        valid = {
            "type": "ThreatFeed",
            "title": "x" * 300,
            "url": "https://example.org/source",
        }
        self.contract.validate_source(valid)

        for update in (
            {"title": "x" * 301},
            {"title": "   "},
            {"url": None},
            {"url": "file:///fictional"},
            {"url": "https://user:secret@example.org/"},
        ):
            with self.subTest(update=update):
                with self.assertRaises(ServiceError):
                    self.contract.validate_source({**valid, **update})

    def test_blank_generic_report_title_is_rejected(self):
        evidence = [{
            "type": "UserReports",
            "title": "Fictional internal title",
            "url": None,
        }]
        with self.assertRaises(ServiceError):
            build_sources(
                self.contract, evidence, [0], user_reports_title="   "
            )

    def test_invalid_response_error_does_not_contain_payload(self):
        payload = fixture("safe")
        payload["summary"] = "<fictional-private-sentinel>"
        with self.assertRaises(ServiceError) as caught:
            self.contract.validate(payload, input_type="text")

        self.assertEqual(str(caught.exception), "internal_error")
        self.assertIsNone(caught.exception.__context__)


if __name__ == "__main__":
    unittest.main(verbosity=2)
