"""Verify fictional adapter records without adopting a provider wire format."""

import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from unittest.mock import Mock

from rasid_ai.errors import ServiceError
from rasid_ai.fact_check import FactCheckReply
from rasid_ai.fact_check_evidence import (
    FactCheckCandidate, decode_fact_check_candidates,
)
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class FactCheckEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.reply = FactCheckReply("Fictional opaque provider response")
        self.candidate = FactCheckCandidate(
            text="Fictional evidence text",
            title="Fictional source",
            url="https://example.org/fact-check",
            source_name="fictional-provider",
            license="fictional-license",
        )

    def decode(self, candidates, **overrides):
        options = dict(
            decode_reply=lambda text: candidates,
            contract=self.contract,
            max_candidates=3,
        )
        options.update(overrides)
        return decode_fact_check_candidates(self.reply, **options)

    def test_adapter_receives_response_and_returns_detached_immutable_candidates(self):
        records = [self.candidate]
        decoder = Mock(return_value=records)
        result = self.decode(records, decode_reply=decoder)
        decoder.assert_called_once_with(self.reply.text)
        records.clear()
        self.assertEqual(result, (self.candidate,))
        self.assertIsNot(result[0], self.candidate)
        with self.assertRaises(FrozenInstanceError):
            result[0].title = "Changed"

    def test_no_matches_returns_empty_candidates_without_verdict(self):
        self.assertEqual(self.decode([]), ())

    def test_public_fact_check_url_rules_are_enforced(self):
        self.assertIsNone(self.decode([replace(self.candidate, url=None)])[0].url)
        for url in ("not-a-url", "file:///private", 3):
            with self.subTest(url=url):
                with self.assertRaises(ServiceError):
                    self.decode([replace(self.candidate, url=url)])

    def test_wrong_shapes_missing_fields_and_candidate_overflow_are_rejected(self):
        records = [
            None, {}, (self.candidate,), [object()],
            [self.candidate] * 4,
        ]
        for field in ("text", "title", "source_name", "license"):
            for value in ("", " ", None):
                records.append([replace(self.candidate, **{field: value})])
        for value in records:
            with self.subTest(kind=type(value).__name__):
                with self.assertRaises(ServiceError):
                    self.decode(value)

    def test_invalid_policy_prevents_decoder_execution(self):
        decoder = Mock()
        for maximum in (0, -1, True, "3"):
            with self.assertRaises(ServiceError):
                self.decode([], decode_reply=decoder, max_candidates=maximum)
        decoder.assert_not_called()

    def test_decoder_failure_is_sanitized_and_candidates_are_not_approved(self):
        decoder = Mock(side_effect=RuntimeError("FICTIONAL_PRIVATE_RESPONSE"))
        with self.assertRaises(ServiceError) as caught:
            self.decode([], decode_reply=decoder)
        self.assertEqual(str(caught.exception), "internal_error")
        self.assertIsNone(caught.exception.__context__)
        candidate = replace(self.candidate, text="FICTIONAL_PRIVATE_EVIDENCE")
        self.assertEqual(repr(candidate), "<FactCheckCandidate content redacted>")
        self.assertFalse(hasattr(candidate, "approved"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
