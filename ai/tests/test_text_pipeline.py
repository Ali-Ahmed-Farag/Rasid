"""Verify text-stage handoffs with existing internal result types."""

import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.response_contract import ResponseContract
from rasid_ai.fact_researcher import FactResearchResult
from rasid_ai.link_checker import LinkAnalysis
from rasid_ai.message_analyzer import MessageAnalysis
from rasid_ai.text_pipeline import run_text_pipeline
from rasid_ai.token_budget import ScanTokenBudget
from rasid_ai.writer_assembly import WriterAssembly


class TextPipelineTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.extracted = {
            "claims": ["Fictional claim"],
            "links": ["https://example.org/check"],
            "phones": [],
            "entities": [],
        }
        self.message_result = MessageAnalysis(
            "Succeeded", self.extracted
        )
        self.link_result = LinkAnalysis("Succeeded", [], [])
        self.research_result = FactResearchResult(
            "Succeeded", [], []
        )
        root = Path(__file__).resolve().parents[1]
        self.contract = ResponseContract(root / "openapi.yaml")
        self.response = json.loads(
            (root / "stub-responses/safe.json").read_text(encoding="utf-8")
        )
        self.writer_result = None
        self.message = AsyncMock(return_value=self.message_result)
        self.links = AsyncMock(return_value=self.link_result)
        self.research = AsyncMock(return_value=self.research_result)
        async def valid_writer(content, *, agents, **kwargs):
            self.writer_result = WriterAssembly(
                {**self.response, "agents": dict(agents)}, ()
            )
            return self.writer_result

        self.writer = AsyncMock(side_effect=valid_writer)
        self.budget = ScanTokenBudget(100)

    async def run_pipeline(self, **overrides):
        options = {
            "contract": self.contract,
            "message_agent": self.message,
            "link_agent": self.links,
            "research_agent": self.research,
            "writer_agent": self.writer,
            "budget": self.budget,
            "timeout_seconds": 5,
        }
        options.update(overrides)
        return await run_text_pipeline("Fictional input", **options)

    async def test_success_passes_extraction_and_component_results(self):
        result = await self.run_pipeline()

        self.assertEqual(
            self.links.await_args.kwargs["extracted_links"],
            self.extracted["links"],
        )
        self.assertIsNone(self.links.await_args.kwargs["input_url"])
        self.assertEqual(
            self.research.await_args.args,
            (self.extracted["claims"],),
        )
        writer_args = self.writer.await_args.kwargs
        self.assertEqual(writer_args["extracted"], self.extracted)
        self.assertIs(writer_args["link_analysis"], self.link_result)
        self.assertIs(writer_args["research"], self.research_result)
        self.assertIs(writer_args["budget"], self.budget)
        self.assertEqual(writer_args["agents"], result.agents)
        self.assertEqual(result.outcomes[-1][1].value, self.writer_result)

    async def test_failed_message_preserves_local_links(self):
        self.message.return_value = MessageAnalysis(
            "Failed",
            {**self.extracted, "claims": []},
            "ai_unavailable",
        )

        result = await self.run_pipeline()

        self.assertEqual(result.agents["messageAnalyzer"], "Failed")
        self.assertEqual(
            self.links.await_args.kwargs["extracted_links"],
            self.extracted["links"],
        )
        self.assertEqual(self.research.await_args.args, ([],))
        self.writer.assert_awaited_once()

    async def test_raised_message_failure_allows_remaining_stages(self):
        self.message.side_effect = ServiceError("ai_unavailable")

        result = await self.run_pipeline()

        self.assertEqual(result.agents["messageAnalyzer"], "Failed")
        self.assertEqual(
            self.links.await_args.kwargs["extracted_links"], []
        )
        self.assertEqual(self.research.await_args.args, ([],))
        self.writer.assert_awaited_once()

    async def test_failed_research_keeps_partial_evidence_for_writer(self):
        partial = FactResearchResult(
            "Failed", [], [], error_code="ai_timeout"
        )
        self.research.return_value = partial

        result = await self.run_pipeline()

        self.assertEqual(result.agents["factResearcher"], "Failed")
        self.assertIs(
            self.writer.await_args.kwargs["research"], partial
        )

    async def test_link_failure_does_not_stop_research_or_writer(self):
        self.links.side_effect = ServiceError("ai_unavailable")

        result = await self.run_pipeline()

        self.assertEqual(result.agents["linkChecker"], "Failed")
        self.research.assert_awaited_once()
        self.writer.assert_awaited_once()
        self.assertIsNone(
            self.writer.await_args.kwargs["link_analysis"]
        )

    async def test_writer_failure_has_no_successful_value(self):
        self.writer.side_effect = ServiceError("ai_unavailable")

        result = await self.run_pipeline()

        self.assertEqual(result.agents["verdictWriter"], "Failed")
        self.assertIsNone(result.outcomes[-1][1].value)

    async def test_privacy_failure_stops_later_stages(self):
        self.message.side_effect = ServiceError("pii_scrub_failed")

        with self.assertRaises(ServiceError) as caught:
            await self.run_pipeline()

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.links.assert_not_called()
        self.research.assert_not_called()
        self.writer.assert_not_called()

    async def test_invalid_callback_prevents_processing(self):
        with self.assertRaises(ServiceError):
            await self.run_pipeline(writer_agent=None)

        self.message.assert_not_called()


    async def test_invalid_writer_response_is_not_successful(self):
        self.writer.side_effect = None
        self.writer.return_value = WriterAssembly({"fixture": True}, ())

        result = await self.run_pipeline()

        self.assertEqual(result.agents["verdictWriter"], "Failed")
        self.assertIsNone(result.outcomes[-1][1].value)

    async def test_incorrect_response_agent_status_is_rejected(self):
        async def wrong_status(content, *, agents, **kwargs):
            incorrect = {**agents, "messageAnalyzer": "Skipped"}
            return WriterAssembly(
                {**self.response, "agents": incorrect}, ()
            )

        self.writer.side_effect = wrong_status
        result = await self.run_pipeline()

        self.assertEqual(result.agents["verdictWriter"], "Failed")
        self.assertIsNone(result.outcomes[-1][1].value)


if __name__ == "__main__":
    unittest.main(verbosity=2)
