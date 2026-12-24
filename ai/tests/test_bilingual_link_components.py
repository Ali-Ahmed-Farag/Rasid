"""Exercise bilingual link and writer components offline."""

import json
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import AsyncMock, patch

from rasid_ai.fact_researcher import FactResearchResult
from rasid_ai.fetch_addresses import FetchTransportError
from rasid_ai.link_checker import check_links
from rasid_ai.link_pipeline import run_link_pipeline
from rasid_ai.llm_adapter import ProviderReply
from rasid_ai.response_contract import BilingualDraftResponseContract
from rasid_ai.safe_fetcher import FetchPolicy
from rasid_ai.stub_llm import StubLlmClient
from rasid_ai.token_budget import ScanTokenBudget
from rasid_ai.verdict_writer import write_bilingual_verdict


ROOT = Path(__file__).resolve().parents[1]


class BilingualLinkComponentTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = BilingualDraftResponseContract(
            ROOT / "drafts/1.1.0-draft/openapi.yaml"
        )
        self.budget = ScanTokenBudget(100)
        self.feed = AsyncMock()
        self.client = StubLlmClient([
            ProviderReply(json.dumps({
                "verdict": "Unsure",
                "category": None,
                "confidence": 0.5,
                "summary": {
                    "ar": "المعلومات المتاحة مش كفاية للحكم على الرابط.",
                    "en": "The available information is insufficient to assess the link.",
                },
                "reasons": [],
            }), 3, 2),
        ])
        self.policy = FetchPolicy(
            allowed_ports=frozenset({80, 443}),
            allowed_media_types=frozenset({"text/plain"}),
            dns_timeout_seconds=1,
            connect_timeout_seconds=1,
            exchange_timeout_seconds=1,
            total_timeout_seconds=2,
            max_header_bytes=1024,
            max_body_bytes=64,
        )

    async def execute(self):
        links = partial(
            check_links,
            contract=self.contract,
            feed_client=self.feed,
            fetch_policy=self.policy,
            feed_timeout_seconds=1,
            unsafe_link_status="Failed",
        )

        async def writer(
            *, input_url, extracted, link_analysis, agents,
            budget, timeout_seconds,
        ):
            self.assertEqual(link_analysis.status, "Failed")
            self.assertEqual(link_analysis.sources, [])

            return await write_bilingual_verdict(
                "فحص رابط.",
                fields={
                    "extracted": extracted,
                    "agents": agents,
                    "ocrText": None,
                },
                input_type="link",
                evidence_is_sufficient=lambda evidence, verdict: False,
                reason_is_supported=lambda reason, evidence: False,
                contract=self.contract,
                research=FactResearchResult("Skipped", [], []),
                scrubber=lambda text: text,
                client=self.client,
                prompt_path=(
                    ROOT / "prompts/verdict-writer/v2-bilingual-draft.txt"
                ),
                budget=budget,
                count_input_tokens=lambda text: 3,
                max_evidence=3,
                max_output_tokens=10,
                timeout_seconds=timeout_seconds,
                max_retries=0,
                retryable_codes=frozenset(),
            )

        result = await run_link_pipeline(
            "https://example.org/path?fictional=private",
            contract=self.contract,
            link_agent=links,
            writer_agent=writer,
            budget=self.budget,
            timeout_seconds=5,
        )
        self.assertEqual(result.agents, {
            "messageAnalyzer": "Skipped",
            "linkChecker": "Failed",
            "factResearcher": "Skipped",
            "verdictWriter": "Succeeded",
        })
        response = result.outcomes[-1][1].value.response
        self.assertEqual(response["verdict"], "Unsure")
        self.assertEqual(response["sources"], [])
        self.assertEqual(response["agents"], result.agents)
        self.assertEqual(
            set(response["summary"]), {"ar", "en"}
        )
        self.contract.validate(response, input_type="link")
        self.assertEqual(self.client.call_count, 1)
        self.assertEqual(self.budget.charged, 5)
        self.feed.lookup.assert_not_called()
        return result

    async def test_private_dns_blocks_connection_and_writer_returns_unsure(self):
        connect = AsyncMock()
        with patch(
            "rasid_ai.safe_fetcher.resolve_target",
            AsyncMock(return_value=("127.0.0.1",)),
        ), patch(
            "rasid_ai.safe_fetcher.open_pinned_connection", connect
        ):
            result = await self.execute()

        connect.assert_not_called()
        link_result = dict(result.outcomes)["linkChecker"].value
        self.assertTrue(link_result.unsafe_blocked)
        self.assertEqual(
            link_result.failures[0].rejection_kind, "destination"
        )

    async def test_transport_failure_does_not_imply_unsafe_verdict(self):
        with patch(
            "rasid_ai.link_checker.fetch_url",
            AsyncMock(side_effect=FetchTransportError()),
        ):
            result = await self.execute()

        link_result = dict(result.outcomes)["linkChecker"].value
        self.assertFalse(link_result.unsafe_blocked)
        self.assertEqual(link_result.error_code, "ai_unavailable")


if __name__ == "__main__":
    unittest.main(verbosity=2)
