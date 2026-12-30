"""Exercise bilingual text and image components with offline providers."""

import json
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import AsyncMock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.image_pipeline import run_image_pipeline
from rasid_ai.fact_researcher import research_facts
from rasid_ai.link_checker import check_links
from rasid_ai.llm_adapter import ProviderReply, ProviderUnavailable
from rasid_ai.message_analyzer import analyze_message
from rasid_ai.message_prompt import load_message_prompt
from rasid_ai.response_contract import BilingualDraftResponseContract
from rasid_ai.safe_fetcher import FetchPolicy
from rasid_ai.stub_llm import StubLlmClient
from rasid_ai.text_pipeline import run_text_pipeline
from rasid_ai.token_budget import ScanTokenBudget
from rasid_ai.verdict_writer import write_bilingual_verdict


ROOT = Path(__file__).resolve().parents[1]


class BilingualTextComponentTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = BilingualDraftResponseContract(
            ROOT / "drafts/1.1.0-draft/openapi.yaml"
        )
        self.budget = ScanTokenBudget(100)
        self.embed = AsyncMock()
        self.fetch = AsyncMock()
        self.writer_client = StubLlmClient([
            ProviderReply(json.dumps({
                "verdict": "Unsure",
                "category": None,
                "confidence": 0.5,
                "summary": {
                    "ar": "الأدلة المتاحة مش كفاية للحكم.",
                    "en": "The available evidence is insufficient.",
                },
                "reasons": [],
            }), 3, 2),
        ])

    async def execute(
        self, message_step, *, scrubber=lambda text: text,
        retrieval=None, support=False, select_evidence=None,
        content="رسالة تجريبية",
    ):
        self.message_client = StubLlmClient([message_step])

        common = {
            "scrubber": scrubber,
            "count_input_tokens": lambda text: 3,
            "max_output_tokens": 10,
            "max_retries": 0,
            "retryable_codes": frozenset(),
        }

        message = partial(
            analyze_message,
            phone_extractor=lambda text: [],
            client=self.message_client,
            prompt=load_message_prompt(
                ROOT / "prompts/message-analyzer/v2.txt"
            ),
            **common,
        )

        links = partial(
            check_links,
            feed_client=None,
            contract=self.contract,
            fetch_policy=FetchPolicy(
                allowed_ports=frozenset({80, 443}),
                allowed_media_types=frozenset({"text/plain"}),
                dns_timeout_seconds=1,
                connect_timeout_seconds=1,
                exchange_timeout_seconds=1,
                total_timeout_seconds=2,
                max_header_bytes=1024,
                max_body_bytes=64,
            ),
            feed_timeout_seconds=1,
            unsafe_link_status="Failed",
        )

        research = partial(
            research_facts,
            contract=self.contract,
            scrubber=scrubber,
            evidence_scrubber=scrubber,
            embed_query=self.embed,
            retriever=retrieval,
            select_evidence=(
                select_evidence if select_evidence is not None
                else lambda batch: batch.select([])
            ),
            source_is_approved=lambda payload: payload.get("sourceName") == "fictional-approved",
            limit=3,
            score_threshold=None,
        )

        async def writer(
            content, *, extracted, link_analysis, research,
            agents, budget, timeout_seconds,
        ):
            self.assertEqual(link_analysis.status, "Skipped")
            self.assertIn(research.status, ("Succeeded", "Failed", "Skipped"))

            return await write_bilingual_verdict(
                content,
                fields={
                    "extracted": extracted,
                    "agents": agents,
                    "ocrText": None,
                },
                input_type="text",
                evidence_is_sufficient=lambda evidence, verdict: support,
                reason_is_supported=lambda reason, evidence: support,
                contract=self.contract,
                research=research,
                client=self.writer_client,
                prompt_path=(
                    ROOT / "prompts/verdict-writer/v2-bilingual-draft.txt"
                ),
                budget=budget,
                timeout_seconds=timeout_seconds,
                max_evidence=3,
                **common,
            )

        with patch("rasid_ai.link_checker.fetch_url", self.fetch):
            return await run_text_pipeline(
                content,
                contract=self.contract,
                message_agent=message,
                link_agent=links,
                research_agent=research,
                writer_agent=writer,
                budget=self.budget,
                timeout_seconds=5,
            )

    async def test_actual_components_return_explicit_unsure(self):
        result = await self.execute(ProviderReply(
            '{"claims":[],"links":[],"entities":[]}', 3, 2
        ))

        self.assertEqual(result.agents, {
            "messageAnalyzer": "Succeeded",
            "linkChecker": "Skipped",
            "factResearcher": "Skipped",
            "verdictWriter": "Skipped",
        })
        response = result.outcomes[-1][1].value.response
        self.assertEqual(response["verdict"], "Unsure")
        self.assertIsNone(response["category"])
        self.assertEqual(response["agents"], result.agents)
        self.contract.validate(response, input_type="text")
        self.assertEqual(self.budget.charged, 5)
        self.assertEqual(self.writer_client.call_count, 0)
        self.fetch.assert_not_called()
        self.embed.assert_not_called()

    async def test_message_provider_failure_skips_writer_without_evidence(self):
        result = await self.execute(ProviderUnavailable())

        self.assertEqual(result.agents["messageAnalyzer"], "Failed")
        self.assertEqual(result.agents["verdictWriter"], "Skipped")
        response = result.outcomes[-1][1].value.response
        self.assertEqual(response["agents"], result.agents)
        self.assertEqual(response["verdict"], "Unsure")
        self.assertEqual(self.writer_client.call_count, 0)
        self.assertEqual(self.budget.charged, 13)

    async def test_real_gate_failure_prevents_both_provider_calls(self):
        with self.assertRaises(ServiceError) as caught:
            await self.execute(
                ProviderReply("unused", 3, 2), scrubber=None
            )

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.assertEqual(self.message_client.call_count, 0)
        self.assertEqual(self.writer_client.call_count, 0)
        self.assertEqual(self.budget.charged, 0)
        self.fetch.assert_not_called()
        self.embed.assert_not_called()


    async def test_retrieved_evidence_reaches_writer_and_cited_source(self):
        source = {
            "type": "KnowledgeBase",
            "title": "Fictional approved source",
            "url": None,
        }
        retrieval = AsyncMock()
        retrieval.retrieve.return_value = [{
            "sourceType": source["type"],
            "title": source["title"],
            "url": source["url"],
            "text": "دليل تجريبي عن الرسالة.",
            "sourceName": "fictional-approved",
        }]
        self.embed.return_value = [1, 0, -1]
        self.writer_client = StubLlmClient([
            ProviderReply(json.dumps({
                "verdict": "Suspicious",
                "category": "Scam",
                "confidence": 0.5,
                "summary": {
                    "ar": "الرسالة محتاجة حذر.",
                    "en": "The message requires caution.",
                },
                "reasons": [{
                    "text": {
                        "ar": "الدليل التجريبي بيدعم الملاحظة.",
                        "en": "The fictional evidence supports the observation.",
                    },
                    "evidence_indices": [0],
                }],
            }), 3, 2),
        ])

        result = await self.execute(
            ProviderReply(
                '{"claims":["رسالة"],"links":[],"entities":[]}', 3, 2
            ),
            retrieval=retrieval,
            support=True,
            select_evidence=lambda batch: batch.select([0]),
        )

        self.assertEqual(result.agents["factResearcher"], "Succeeded")
        self.assertEqual(result.agents["verdictWriter"], "Succeeded")
        assembly = result.outcomes[-1][1].value
        self.assertEqual(assembly.response["sources"], [source])
        self.assertEqual(assembly.reason_source_indices, ((0,),))
        self.assertEqual(
            assembly.response["reasons"],
            [{
                "ar": "الدليل التجريبي بيدعم الملاحظة.",
                "en": "The fictional evidence supports the observation.",
            }],
        )
        self.assertEqual(
            set(assembly.response["summary"]), {"ar", "en"}
        )
        self.assertEqual(assembly.response["agents"], result.agents)
        self.contract.validate(assembly.response, input_type="text")
        self.embed.assert_awaited_once_with("رسالة")
        retrieval.retrieve.assert_awaited_once()
        self.assertEqual(self.budget.charged, 10)

    async def test_retrieval_failure_preserves_explicit_unsure_path(self):
        retrieval = AsyncMock()
        retrieval.retrieve.side_effect = ServiceError("ai_unavailable")
        self.embed.return_value = [1, 0, -1]

        result = await self.execute(
            ProviderReply(
                '{"claims":["رسالة"],"links":[],"entities":[]}', 3, 2
            ),
            retrieval=retrieval,
        )

        self.assertEqual(result.agents["factResearcher"], "Failed")
        self.assertEqual(result.agents["verdictWriter"], "Skipped")
        response = result.outcomes[-1][1].value.response
        self.assertEqual(response["verdict"], "Unsure")
        self.assertEqual(response["sources"], [])
        self.assertEqual(response["agents"], result.agents)
        self.assertEqual(self.writer_client.call_count, 0)


    async def test_image_ocr_runs_actual_text_components(self):
        raw_ocr = "رسالة تجريبية من صورة"

        async def analyze(content, *, budget, timeout_seconds):
            self.assertIs(budget, self.budget)
            self.assertEqual(content, raw_ocr)
            return await self.execute(
                ProviderReply(
                    '{"claims":[],"links":[],"entities":[]}', 3, 2
                ),
                content=content,
            )

        result = await run_image_pipeline(
            b"fictional-image",
            ocr=AsyncMock(return_value=raw_ocr),
            analyze_text=analyze,
            contract=self.contract,
            budget=self.budget,
            timeout_seconds=5,
        )

        self.assertEqual(result.response["ocrText"], raw_ocr)
        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertEqual(
            result.response["agents"], result.pipeline.agents
        )
        self.assertEqual(self.message_client.call_count, 1)
        self.assertEqual(self.writer_client.call_count, 0)
        self.assertEqual(self.budget.charged, 5)
        self.assertEqual(
            set(result.response["summary"]), {"ar", "en"}
        )
        self.contract.validate(result.response, input_type="image")

    async def test_short_image_ocr_never_enters_text_components(self):
        analyze = AsyncMock()

        result = await run_image_pipeline(
            b"fictional-image",
            ocr=AsyncMock(return_value="ا ب ج د"),
            analyze_text=analyze,
            contract=self.contract,
            budget=self.budget,
            timeout_seconds=5,
        )

        analyze.assert_not_called()
        self.assertEqual(self.writer_client.call_count, 0)
        self.assertEqual(self.budget.charged, 0)
        self.assertEqual(result.response["ocrText"], "")
        self.assertEqual(
            set(result.response["summary"]), {"ar", "en"}
        )
        self.assertEqual(
            set(result.response["agents"].values()), {"Skipped"}
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
