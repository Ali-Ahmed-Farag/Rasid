"""Verify bilingual pipeline isolation and failure behavior offline."""

import asyncio
import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.fact_researcher import FactResearchResult, ResearchEvidence
from rasid_ai.link_checker import LinkAnalysis
from rasid_ai.llm_adapter import ProviderReply, ProviderUnavailable
from rasid_ai.message_analyzer import MessageAnalysis
from rasid_ai.response_contract import (
    BilingualDraftResponseContract,
    ResponseContract,
)
from rasid_ai.stub_llm import StubLlmClient
from rasid_ai.text_pipeline import run_text_pipeline
from rasid_ai.token_budget import (
    ScanTokenBudget,
    TokenBudgetExceeded,
)
from rasid_ai.verdict_writer import write_bilingual_verdict


ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "drafts/1.1.0-draft"
PROMPT = ROOT / "prompts/verdict-writer/v2-bilingual-draft.txt"


class BilingualPipelineSafetyTests(
    unittest.IsolatedAsyncioTestCase
):

    def setUp(self):
        self.contract = BilingualDraftResponseContract(
            DRAFT / "openapi.yaml"
        )
        self.budget = ScanTokenBudget(100)

        self.extracted = {
            "claims": [],
            "links": [],
            "phones": [],
            "entities": [],
        }

        self.message = AsyncMock(
            return_value=MessageAnalysis(
                "Succeeded", self.extracted
            )
        )

        self.links = AsyncMock(
            return_value=LinkAnalysis("Skipped", [], [])
        )

        self.research = AsyncMock(
            return_value=FactResearchResult(
                "Succeeded",
                [{
                    "type": "KnowledgeBase",
                    "title": "Fictional integration evidence",
                    "url": None,
                }],
                [],
                evidence=(
                    ResearchEvidence(
                        0, 0, 0, "Fictional evidence"
                    ),
                ),
            )
        )

        self.client = StubLlmClient([
            self.unsure_reply()
        ])

    @staticmethod
    def unsure_reply():
        return ProviderReply(
            json.dumps({
                "verdict": "Unsure",
                "category": None,
                "confidence": 0.5,
                "summary": {
                    "ar": "الأدلة مش كفاية للحكم.",
                    "en": "The evidence is insufficient.",
                },
                "reasons": [],
            }),
            3,
            2,
        )

    def make_writer(
        self, *, client=None, scrubber=lambda text: text,
        support=False,
    ):
        selected_client = (
            self.client if client is None else client
        )

        async def writer(
            content, *, extracted, link_analysis, research,
            agents, budget, timeout_seconds,
        ):
            return await write_bilingual_verdict(
                content,
                fields={
                    "extracted": extracted,
                    "agents": agents,
                    "ocrText": None,
                },
                input_type="text",
                evidence_is_sufficient=(
                    lambda evidence, verdict: support
                ),
                reason_is_supported=(
                    lambda reason, evidence: support
                ),
                contract=self.contract,
                research=research,
                scrubber=scrubber,
                client=selected_client,
                prompt_path=PROMPT,
                budget=budget,
                count_input_tokens=lambda text: 3,
                max_evidence=3,
                max_output_tokens=10,
                timeout_seconds=timeout_seconds,
                max_retries=0,
                retryable_codes=frozenset(),
            )

        return AsyncMock(side_effect=writer)

    async def execute(self, **overrides):
        options = {
            "contract": self.contract,
            "message_agent": self.message,
            "link_agent": self.links,
            "research_agent": self.research,
            "writer_agent": self.make_writer(),
            "budget": self.budget,
            "timeout_seconds": 5,
        }
        options.update(overrides)

        return await run_text_pipeline(
            "Fictional input", **options
        )

    async def test_concurrent_requests_keep_evidence_isolated(self):
        async def request(label):
            source = {
                "type": "KnowledgeBase",
                "title": f"Fictional source {label}",
                "url": None,
            }

            research = FactResearchResult(
                "Succeeded",
                [source],
                [],
                evidence=(
                    ResearchEvidence(
                        0, 0, 0, f"Fictional evidence {label}"
                    ),
                ),
            )

            client = StubLlmClient([
                ProviderReply(
                    json.dumps({
                        "verdict": "Suspicious",
                        "category": "Scam",
                        "confidence": 0.5,
                        "summary": {
                            "ar": f"ملخص تجريبي {label}",
                            "en": f"Fictional summary {label}",
                        },
                        "reasons": [{
                            "text": {
                                "ar": f"سبب تجريبي {label}",
                                "en": f"Fictional reason {label}",
                            },
                            "evidence_indices": [0],
                        }],
                    }),
                    3,
                    2,
                ),
            ])

            budget = ScanTokenBudget(100)

            result = await self.execute(
                message_agent=AsyncMock(
                    return_value=MessageAnalysis(
                        "Succeeded",
                        {
                            "claims": [],
                            "links": [],
                            "phones": [],
                            "entities": [],
                        },
                    )
                ),
                link_agent=AsyncMock(
                    return_value=LinkAnalysis("Skipped", [], [])
                ),
                research_agent=AsyncMock(
                    return_value=research
                ),
                writer_agent=self.make_writer(
                    client=client,
                    support=True,
                ),
                budget=budget,
            )

            self.assertEqual(
                result.agents["verdictWriter"], "Succeeded"
            )

            assembly = result.outcomes[-1][1].value

            self.assertEqual(
                assembly.response["sources"], [source]
            )
            self.assertEqual(
                assembly.reason_source_indices, ((0,),)
            )
            self.assertEqual(client.call_count, 1)
            self.assertEqual(budget.charged, 5)

            return assembly.response

        first, second = await asyncio.gather(
            request("ALPHA"),
            request("BETA"),
        )

        self.assertNotIn(
            "BETA", json.dumps(first, ensure_ascii=False)
        )
        self.assertNotIn(
            "ALPHA", json.dumps(second, ensure_ascii=False)
        )
        self.assertEqual(self.budget.charged, 0)

    async def test_active_pipeline_rejects_bilingual_response(self):
        active = ResponseContract(ROOT / "openapi.yaml")

        result = await self.execute(contract=active)

        outcome = dict(result.outcomes)["verdictWriter"]

        self.assertEqual(outcome.status, "Failed")
        self.assertEqual(outcome.error_code, "internal_error")
        self.assertIsNone(outcome.value)

    async def test_shared_deadline_stops_later_agents(self):
        cancelled = asyncio.Event()

        async def blocked(*args, **kwargs):
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()

        self.message.side_effect = blocked
        writer = self.make_writer()

        result = await self.execute(
            writer_agent=writer,
            timeout_seconds=0.2,
        )

        self.assertTrue(cancelled.is_set())

        outcomes = dict(result.outcomes)

        for name in (
            "messageAnalyzer",
            "linkChecker",
            "factResearcher",
            "verdictWriter",
        ):
            self.assertEqual(outcomes[name].status, "Failed")
            self.assertEqual(
                outcomes[name].error_code, "ai_timeout"
            )

        self.links.assert_not_called()
        self.research.assert_not_called()
        writer.assert_not_called()
        self.assertEqual(self.client.call_count, 0)
        self.assertEqual(self.budget.charged, 0)

    async def test_budget_exhaustion_prevents_writer_provider_call(self):
        budget = ScanTokenBudget(12)

        with self.assertRaises(TokenBudgetExceeded):
            await self.execute(budget=budget)

        self.assertEqual(self.client.call_count, 0)
        self.assertEqual(budget.charged, 0)

    async def test_writer_failure_does_not_fabricate_response(self):
        client = StubLlmClient([
            ProviderUnavailable()
        ])

        result = await self.execute(
            writer_agent=self.make_writer(client=client)
        )

        outcome = dict(result.outcomes)["verdictWriter"]

        self.assertEqual(outcome.status, "Failed")
        self.assertEqual(outcome.error_code, "ai_unavailable")
        self.assertIsNone(outcome.value)
        self.assertEqual(client.call_count, 1)

    async def test_writer_privacy_failure_stops_provider_call(self):
        def broken_scrubber(text):
            raise RuntimeError("PRIVATE_TEST_SENTINEL")

        with self.assertRaises(ServiceError) as caught:
            await self.execute(
                writer_agent=self.make_writer(
                    scrubber=broken_scrubber
                )
            )

        self.assertEqual(
            caught.exception.code, "pii_scrub_failed"
        )
        self.assertNotIn(
            "PRIVATE_TEST_SENTINEL", str(caught.exception)
        )
        self.assertEqual(self.client.call_count, 0)
        self.assertEqual(self.budget.charged, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
