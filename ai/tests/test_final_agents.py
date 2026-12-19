"""Reject unexpected agent fields at validation and assembly boundaries."""

import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from rasid_ai.errors import ServiceError
from rasid_ai.response_assembler import assemble_response
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "messageAnalyzer", "linkChecker", "factResearcher", "verdictWriter",
}


class FinalAgentBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")

    def fixture(self, mode):
        name = "empty-ocr" if mode == "image" else "safe"
        path = ROOT / "stub-responses" / f"{name}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def validate(self, payload, mode):
        return self.contract.validate(payload, input_type=mode)

    def assemble(self, payload, mode):
        return assemble_response(
            self.contract,
            payload,
            input_type=mode,
            retrieved_evidence=[],
            selected_indices=[],
        )

    def assert_rejected(self, payload, mode):
        original = copy.deepcopy(payload)
        for call in (self.validate, self.assemble):
            with self.subTest(boundary=call.__name__, mode=mode):
                with self.assertRaises(ServiceError) as caught:
                    call(payload, mode)
                self.assertEqual(str(caught.exception), "internal_error")
                self.assertIsNone(caught.exception.__context__)
                self.assertEqual(payload, original)

    def test_exact_four_final_agents_pass_for_all_input_types(self):
        for mode in ("text", "link", "image"):
            for call in (self.validate, self.assemble):
                with self.subTest(mode=mode, boundary=call.__name__):
                    payload = self.fixture(mode)
                    result = call(payload, mode)
                    self.assertEqual(set(result["agents"]), EXPECTED)
                    self.assertEqual(result["agents"], payload["agents"])
                    result["agents"]["messageAnalyzer"] = "Failed"
                    self.assertNotEqual(result["agents"], payload["agents"])

    def test_extra_agent_is_rejected_without_echo(self):
        for mode in ("text", "link", "image"):
            payload = self.fixture(mode)
            payload["agents"]["FICTIONAL_PRIVATE_AGENT"] = "Succeeded"
            self.assert_rejected(payload, mode)

    def test_each_missing_agent_is_rejected(self):
        for mode in ("text", "link", "image"):
            for name in EXPECTED:
                with self.subTest(missing=name):
                    payload = self.fixture(mode)
                    del payload["agents"][name]
                    self.assert_rejected(payload, mode)

    def test_four_keys_with_a_renamed_agent_are_rejected(self):
        payload = self.fixture("text")
        payload["agents"]["unexpected"] = payload["agents"].pop(
            "verdictWriter"
        )
        self.assertEqual(len(payload["agents"]), 4)
        self.assert_rejected(payload, "text")

    def test_invalid_agent_containers_are_rejected(self):
        for value in (None, [], {}, "fictional", 42):
            with self.subTest(value_type=type(value).__name__):
                payload = self.fixture("text")
                payload["agents"] = value
                self.assert_rejected(payload, "text")

    def test_nonfinal_and_invalid_state_values_are_rejected(self):
        for value in (
            "Pending", "Running", "Unknown", "", None, True, 42, [], {},
        ):
            with self.subTest(value_type=type(value).__name__, value=value):
                payload = self.fixture("text")
                payload["agents"]["messageAnalyzer"] = value
                self.assert_rejected(payload, "text")

    def test_invalid_agents_are_rejected_before_source_assembly(self):
        payload = self.fixture("text")
        payload["agents"]["unexpected"] = "Succeeded"
        with patch("rasid_ai.response_assembler.build_sources") as builder:
            with self.assertRaises(ServiceError):
                self.assemble(payload, "text")
        builder.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
