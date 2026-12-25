"""Verify pipeline response extraction and safe failure mapping."""

import unittest
from unittest.mock import Mock

from rasid_ai.agent_runner import AgentOutcome
from rasid_ai.analysis_bridge import extract_pipeline_response
from rasid_ai.errors import ServiceError
from rasid_ai.orchestrator import PipelineResult
from rasid_ai.writer_assembly import WriterAssembly


class AnalysisBridgeTests(unittest.TestCase):

    def setUp(self):
        self.contract = Mock()
        self.agents = {
            "messageAnalyzer": "Succeeded",
            "linkChecker": "Skipped",
            "factResearcher": "Skipped",
            "verdictWriter": "Succeeded",
        }

    def make_result(self, writer):
        return PipelineResult((
            ("messageAnalyzer", AgentOutcome("Succeeded")),
            ("linkChecker", AgentOutcome("Skipped")),
            ("factResearcher", AgentOutcome("Skipped")),
            ("verdictWriter", writer),
        ))

    def extract(self, result):
        return extract_pipeline_response(
            result,
            contract=self.contract,
            input_type="text",
        )

    def assert_error(self, result, code):
        with self.assertRaises(ServiceError) as caught:
            self.extract(result)
        self.assertEqual(caught.exception.code, code)

    def test_successful_writer_response(self):
        response = {"agents": self.agents}
        self.contract.validate.return_value = response
        result = self.make_result(AgentOutcome(
            "Succeeded", WriterAssembly(response, ())
        ))
        self.assertEqual(self.extract(result), response)
        self.contract.validate.assert_called_once_with(
            response, input_type="text"
        )

    def test_known_writer_failures(self):
        for code in (
            "ai_timeout",
            "ai_unavailable",
            "pii_scrub_failed",
            "rate_limited",
        ):
            with self.subTest(code=code):
                self.assert_error(
                    self.make_result(AgentOutcome(
                        "Failed", error_code=code
                    )),
                    code,
                )
        self.contract.validate.assert_not_called()

    def test_unknown_writer_failure(self):
        self.assert_error(
            self.make_result(AgentOutcome(
                "Failed", error_code="validation_error"
            )),
            "internal_error",
        )

    def test_writer_failure_without_code(self):
        self.assert_error(
            self.make_result(AgentOutcome("Failed")),
            "internal_error",
        )

    def test_skipped_writer(self):
        self.assert_error(
            self.make_result(AgentOutcome("Skipped")),
            "internal_error",
        )

    def test_missing_writer(self):
        self.assert_error(
            PipelineResult(()), "internal_error"
        )

    def test_invalid_pipeline_result(self):
        self.assert_error(None, "internal_error")

    def test_invalid_writer_value(self):
        self.assert_error(
            self.make_result(AgentOutcome("Succeeded", {})),
            "internal_error",
        )

    def test_agent_status_mismatch(self):
        response = {"agents": self.agents}
        self.contract.validate.return_value = {"agents": {}}

        self.assert_error(
            self.make_result(AgentOutcome(
                "Succeeded", WriterAssembly(response, ())
            )),
            "internal_error",
        )

    def test_contract_validation_failure(self):
        self.contract.validate.side_effect = ServiceError(
            "internal_error"
        )

        self.assert_error(
            self.make_result(AgentOutcome(
                "Succeeded", WriterAssembly({}, ())
            )),
            "internal_error",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
