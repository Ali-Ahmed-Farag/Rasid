"""Verify support policy control flow using fictional local substitutes."""

import json
import unittest
from pathlib import Path
from unittest.mock import Mock

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.fact_researcher import FactResearchResult, ResearchEvidence
from rasid_ai.response_contract import ResponseContract
from rasid_ai.verdict_policy import assess_verdict_support
from rasid_ai.writer_evidence import prepare_writer_evidence, parse_bound_verdict

ROOT = Path(__file__).resolve().parents[1]


class VerdictPolicyTests(unittest.TestCase):
    def snapshot(self, empty=False):
        result = FactResearchResult(
            "Succeeded",
            [] if empty else [{
                "type": "KnowledgeBase", "title": "Fictional source", "url": None,
            }],
            [],
            evidence=() if empty else (
                ResearchEvidence(0, 0, 0, "Fictional evidence"),
            ),
        )
        return prepare_writer_evidence(
            ResponseContract(ROOT / "openapi.yaml"),
            result, evidence_scrubber=lambda text: text, max_evidence=3,
        )

    def bound(self, snapshot, verdict="Suspicious", empty=False):
        return parse_bound_verdict(json.dumps({
            "verdict": verdict,
            "category": None if verdict == "Unsure" else "Scam",
            "confidence": 0.5,
            "summary": "Fictional summary",
            "reasons": [] if empty else [{
                "text": "Fictional reason", "evidence_indices": [0],
            }],
        }), snapshot)

    def assess(self, snapshot, bound, **overrides):
        options = dict(
            evidence_is_sufficient=lambda evidence, verdict: True,
            reason_is_supported=lambda reason, evidence: True,
        )
        options.update(overrides)
        return assess_verdict_support(snapshot, bound, **options)

    def test_supported_sufficient_draft_can_proceed_without_confidence_rewrite(self):
        snapshot = self.snapshot()
        bound = self.bound(snapshot)
        decision = self.assess(snapshot, bound)
        self.assertTrue(decision.evidence_sufficient)
        self.assertTrue(decision.proposed_verdict_allowed)
        self.assertEqual(bound.draft.confidence, 0.5)

    def test_insufficient_evidence_blocks_non_unsure_but_allows_unsure(self):
        snapshot = self.snapshot()
        for verdict in ("Safe", "Suspicious", "Dangerous", "Unsure"):
            decision = self.assess(
                snapshot, self.bound(snapshot, verdict),
                evidence_is_sufficient=lambda evidence, verdict: False,
            )
            self.assertFalse(decision.evidence_sufficient)
            self.assertEqual(decision.proposed_verdict_allowed, verdict == "Unsure")

    def test_empty_evidence_cannot_be_approved_by_a_true_callback(self):
        snapshot = self.snapshot(empty=True)
        for verdict in ("Safe", "Unsure"):
            decision = self.assess(
                snapshot, self.bound(snapshot, verdict, empty=True)
            )
            self.assertFalse(decision.evidence_sufficient)
            self.assertEqual(decision.proposed_verdict_allowed, verdict == "Unsure")

    def test_unsupported_reason_is_removed(self):
        snapshot = self.snapshot()
        decision = self.assess(
            snapshot,
            self.bound(snapshot),
            reason_is_supported=lambda reason, evidence: False,
        )
        self.assertFalse(decision.evidence_sufficient)
        self.assertFalse(decision.proposed_verdict_allowed)
        self.assertEqual(decision.retained_reason_indices, ())

    def test_missing_invalid_and_failing_policies_fail_without_content(self):
        snapshot = self.snapshot()
        bound = self.bound(snapshot)
        for callback in (
            None, lambda evidence, verdict: "yes",
            Mock(side_effect=ValueError("FICTIONAL_PRIVATE_POLICY")),
        ):
            with self.assertRaises(ServiceError) as caught:
                self.assess(snapshot, bound, evidence_is_sufficient=callback)
            self.assertEqual(str(caught.exception), "internal_error")
            self.assertIsNone(caught.exception.__context__)

    def test_cross_request_binding_is_checked_before_policies(self):
        first = self.snapshot()
        second = self.snapshot()
        sufficient = Mock(return_value=True)
        support = Mock(return_value=True)
        with self.assertRaises(ServiceError):
            self.assess(
                second, self.bound(first),
                evidence_is_sufficient=sufficient,
                reason_is_supported=support,
            )
        sufficient.assert_not_called()
        support.assert_not_called()

    def test_policy_mutation_does_not_change_snapshot(self):
        snapshot = self.snapshot()

        def mutating(reason, evidence):
            evidence[0]["text"] = "Changed policy copy"
            return True

        self.assess(
            snapshot, self.bound(snapshot), reason_is_supported=mutating
        )
        self.assertEqual(
            snapshot.prompt_evidence()[0]["text"], "Fictional evidence"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
