"""Verify URL-only coordination with explicit offline callbacks."""

import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.link_checker import LinkAnalysis
from rasid_ai.link_pipeline import run_link_pipeline
from rasid_ai.response_contract import ResponseContract
from rasid_ai.token_budget import ScanTokenBudget
from rasid_ai.writer_assembly import WriterAssembly


ROOT = Path(__file__).resolve().parents[1]


class LinkPipelineTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.budget = ScanTokenBudget(100)
        self.link_result = LinkAnalysis("Succeeded", [], [])
        self.links = AsyncMock(return_value=self.link_result)
        self.fields = json.loads(
            (ROOT / "stub-responses/safe.json").read_text(
                encoding="utf-8"
            )
        )

        async def writer(
            *, input_url, extracted, link_analysis, agents,
            budget, timeout_seconds,
        ):
            return WriterAssembly({
                **self.fields,
                "extracted": extracted,
                "agents": dict(agents),
                "ocrText": None,
            }, ())

        self.writer = AsyncMock(side_effect=writer)

    async def run_pipeline(self, url=None, **overrides):
        options = {
            "contract": self.contract,
            "link_agent": self.links,
            "writer_agent": self.writer,
            "budget": self.budget,
            "timeout_seconds": 5,
        }
        options.update(overrides)
        return await run_link_pipeline(
            "HTTPS://Example.ORG/path?q=fictional#fragment"
            if url is None else url,
            **options,
        )

    async def test_url_only_statuses_and_local_handoff(self):
        result = await self.run_pipeline()

        self.assertEqual(result.agents, {
            "messageAnalyzer": "Skipped",
            "linkChecker": "Succeeded",
            "factResearcher": "Skipped",
            "verdictWriter": "Succeeded",
        })
        args = self.writer.await_args.kwargs
        self.assertEqual(
            args["input_url"],
            "https://example.org/path?q=fictional",
        )
        self.assertEqual(
            args["extracted"]["links"], [args["input_url"]]
        )
        self.assertIs(args["link_analysis"], self.link_result)
        self.assertIs(args["budget"], self.budget)
        self.assertEqual(args["agents"], result.agents)
        response = result.outcomes[-1][1].value.response
        self.contract.validate(response, input_type="link")

    async def test_link_failure_still_reaches_writer(self):
        self.links.side_effect = ServiceError("ai_unavailable")

        result = await self.run_pipeline()

        self.assertEqual(result.agents["linkChecker"], "Failed")
        self.assertEqual(result.agents["verdictWriter"], "Succeeded")
        self.assertIsNone(
            self.writer.await_args.kwargs["link_analysis"]
        )

    async def test_failed_link_result_keeps_partial_sources(self):
        partial = LinkAnalysis(
            "Failed",
            [{
                "type": "ThreatFeed",
                "title": "Fictional feed",
                "url": "https://feed.example/source",
            }],
            [],
            error_code="ai_unavailable",
        )
        self.links.return_value = partial

        result = await self.run_pipeline()

        self.assertEqual(result.agents["linkChecker"], "Failed")
        self.assertIs(
            self.writer.await_args.kwargs["link_analysis"], partial
        )

    async def test_credentials_are_rejected_before_callbacks(self):
        with self.assertRaises(ServiceError):
            await self.run_pipeline(
                url="https://user:fictional@example.org/"
            )

        self.links.assert_not_called()
        self.writer.assert_not_called()

    async def test_privacy_failure_prevents_writer(self):
        self.links.side_effect = ServiceError("pii_scrub_failed")

        with self.assertRaises(ServiceError) as caught:
            await self.run_pipeline()

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.writer.assert_not_called()

    async def test_invalid_writer_response_is_failed(self):
        self.writer.side_effect = None
        self.writer.return_value = WriterAssembly(
            {"fixture": True}, ()
        )

        result = await self.run_pipeline()

        self.assertEqual(result.agents["verdictWriter"], "Failed")
        self.assertIsNone(result.outcomes[-1][1].value)

    async def test_wrong_response_status_is_rejected(self):
        async def wrong_writer(**kwargs):
            agents = {
                **kwargs["agents"],
                "messageAnalyzer": "Succeeded",
            }
            return WriterAssembly({
                **self.fields,
                "agents": agents,
                "ocrText": None,
            }, ())

        self.writer.side_effect = wrong_writer
        result = await self.run_pipeline()

        self.assertEqual(result.agents["verdictWriter"], "Failed")
        self.assertIsNone(result.outcomes[-1][1].value)


if __name__ == "__main__":
    unittest.main(verbosity=2)
