"""Verify evidence-bound source selection against the current contract."""

import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.response_contract import ResponseContract
from rasid_ai.sources import build_sources
from test_contract import AI_ROOT


class SourceBuilderTests(unittest.TestCase):
    def setUp(self):
        self.contract = ResponseContract(AI_ROOT / "openapi.yaml")

    def evidence(self, title="Fictional evidence", url=None, kind="KnowledgeBase"):
        return {"type": kind, "title": title, "url": url}

    def test_selection_preserves_order_and_deduplicates(self):
        evidence = [
            self.evidence("First", "https://example.org/one"),
            self.evidence("Second", "https://example.org/two"),
            self.evidence("Duplicate title", "https://example.org/one"),
        ]
        result = build_sources(self.contract, evidence, [1, 0, 2, 0])
        self.assertEqual(
            [source["url"] for source in result],
            ["https://example.org/two", "https://example.org/one"],
        )

    def test_unknown_or_invalid_selection_is_rejected(self):
        for selection in ([1], [-1], [True], ["0"]):
            with self.subTest(selection=selection):
                with self.assertRaises(ServiceError):
                    build_sources(
                        self.contract, [self.evidence()], selection
                    )

    def test_source_type_url_rules_are_enforced(self):
        for source in (
            self.evidence(kind="ThreatFeed"),
            self.evidence(url="https://example.org/", kind="UserReports"),
            self.evidence(url="https://example.org/", kind="ModelAnalysis"),
            self.evidence(kind="fictional-invalid"),
        ):
            with self.subTest(source=source):
                with self.assertRaises(ServiceError):
                    build_sources(
                        self.contract, [source], [0],
                        user_reports_title="بلاغات مستخدمين مجهولي الهوية تمت مراجعتها",
                    )

    def test_reports_use_approved_generic_title(self):
        evidence = [self.evidence("fictional-private-title", kind="UserReports")]
        default = build_sources(self.contract, evidence, [0])
        self.assertEqual(default[0]["title"], "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها")
        with self.assertRaises(ServiceError):
            build_sources(
                self.contract, evidence, [0], user_reports_title="private"
            )

        result = build_sources(
            self.contract, evidence, [0],
            user_reports_title="بلاغات مستخدمين مجهولي الهوية تمت مراجعتها",
        )
        self.assertEqual(result[0]["title"], "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها")
        self.assertEqual(evidence[0]["title"], "fictional-private-title")

    def test_sources_are_trimmed_after_ordered_deduplication(self):
        evidence = [self.evidence(f"Fictional {index}") for index in range(9)]
        result = build_sources(
            self.contract, evidence, [0, 0] + list(range(1, 9))
        )
        self.assertEqual(len(result), 8)
        self.assertEqual(
            [item["title"] for item in result],
            [f"Fictional {index}" for index in range(8)],
        )

    def test_output_is_detached_and_contains_only_public_source_fields(self):
        evidence = [self.evidence()]
        evidence[0]["internal_fixture"] = "not-a-response-field"
        result = build_sources(self.contract, evidence, [0])
        self.assertEqual(set(result[0]), {"type", "title", "url"})
        result[0]["title"] = "Changed"
        self.assertEqual(evidence[0]["title"], "Fictional evidence")

    def test_no_selected_evidence_returns_no_sources(self):
        self.assertEqual(build_sources(self.contract, [], []), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
