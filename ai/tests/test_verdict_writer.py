"""Exercise the gated verdict writer with fictional provider replies."""

import asyncio
import json
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.llm_adapter import LlmClient, ProviderReply
from rasid_ai.response_contract import ResponseContract
from rasid_ai.token_budget import ScanTokenBudget
from rasid_ai.writer_prompt import load_writer_prompt
from rasid_ai.verdict_writer import generate_verdict, write_verdict
from rasid_ai.writer_assembly import EvidenceInsufficient
from rasid_ai.writer_evidence import resolve_writer_citations
from rasid_ai.fact_researcher import FactResearchResult, ResearchEvidence
from rasid_ai.llm_adapter import ProviderUnavailable
from rasid_ai.token_budget import TokenBudgetExceeded


ROOT = Path(__file__).resolve().parents[1]


class VerdictWriterTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")
        self.source = {
            "type": "KnowledgeBase",
            "title": "Fictional source",
            "url": "https://example.org/private-source",
        }
        self.research = FactResearchResult(
            "Succeeded", [self.source], [],
            evidence=(
                ResearchEvidence(0, 0, 0, "PRIVATE_EVIDENCE"),
            ),
        )
        self.client = AsyncMock(spec=LlmClient)
        self.counter = Mock(return_value=3)
        self.budget = ScanTokenBudget(100)
        self.prompt = load_writer_prompt(
            ROOT / "prompts/verdict-writer/v1.txt"
        )
        self.value = {
            "verdict": "Suspicious",
            "category": "Scam",
            "confidence": 0.5,
            "summary": "Fictional summary",
            "reasons": [{
                "text": "Fictional reason",
                "evidence_indices": [0],
            }],
        }
        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )
        self.scrubber = Mock(side_effect=lambda text: text.replace(
            "PRIVATE_INPUT", "Cleaned input"
        ).replace("PRIVATE_EVIDENCE", "Cleaned evidence"))

    async def generate(self, **overrides):
        options = dict(
            contract=self.contract,
            research=self.research,
            scrubber=self.scrubber,
            client=self.client,
            prompt=self.prompt,
            budget=self.budget,
            count_input_tokens=self.counter,
            max_evidence=3,
            max_output_tokens=10,
            timeout_seconds=1,
            max_retries=0,
            retryable_codes=frozenset(),
        )
        options.update(overrides)
        return await generate_verdict("PRIVATE_INPUT", **options)

    async def test_successful_writer_binds_actual_evidence(self):
        snapshot, bound = await self.generate()
        citations = resolve_writer_citations(snapshot, bound)

        self.assertEqual(bound.draft.verdict, "Suspicious")
        self.assertEqual(citations.sources, [self.source])
        self.assertEqual(citations.reason_source_indices, ((0,),))
        self.assertEqual(self.budget.charged, 5)

    async def test_provider_receives_only_scrubbed_content(self):
        await self.generate()

        self.client.complete.assert_awaited_once()
        sent = self.client.complete.await_args.kwargs["text"]
        payload = json.loads(sent)

        self.assertEqual(payload["instructions"], self.prompt)
        self.assertEqual(payload["untrusted_text"], "Cleaned input")
        self.assertEqual(payload["untrusted_evidence"], [{
            "evidence_index": 0,
            "text": "Cleaned evidence",
        }])
        self.assertNotIn("PRIVATE_INPUT", sent)
        self.assertNotIn("PRIVATE_EVIDENCE", sent)
        self.assertNotIn("example.org", sent)
        self.counter.assert_called_once_with(sent)

    async def test_missing_scrubber_blocks_provider(self):
        with self.assertRaises(ServiceError) as caught:
            await self.generate(scrubber=None)

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.complete.assert_not_called()
        self.counter.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_evidence_scrub_failure_blocks_provider(self):
        self.scrubber.side_effect = RuntimeError("PRIVATE_FAILURE")

        with self.assertRaises(ServiceError) as caught:
            await self.generate()

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.assertNotIn("PRIVATE_FAILURE", str(caught.exception))
        self.assertIsNone(caught.exception.__context__)
        self.client.complete.assert_not_called()
        self.counter.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_input_scrub_failure_blocks_provider(self):
        def scrub(text):
            if text == "PRIVATE_INPUT":
                raise RuntimeError("PRIVATE_FAILURE")
            return "Cleaned evidence"

        with self.assertRaises(ServiceError) as caught:
            await self.generate(scrubber=scrub)

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.complete.assert_not_called()
        self.counter.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_malformed_output_is_rejected(self):
        self.client.complete.return_value = ProviderReply(
            "Not valid JSON", 3, 2
        )

        with self.assertRaises(InvalidModelOutput):
            await self.generate()

        self.client.complete.assert_awaited_once()
        self.assertEqual(self.budget.charged, 5)

    async def test_unknown_evidence_reference_is_rejected(self):
        self.value["reasons"][0]["evidence_indices"] = [99]
        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )

        with self.assertRaises(InvalidModelOutput):
            await self.generate()

        self.client.complete.assert_awaited_once()

    async def test_insufficient_budget_blocks_provider(self):
        budget = ScanTokenBudget(12)

        with self.assertRaises(TokenBudgetExceeded):
            await self.generate(budget=budget)

        self.client.complete.assert_not_called()
        self.assertEqual(budget.charged, 0)

    async def test_retry_preserves_payload_and_charges_both_attempts(self):
        self.client.complete.side_effect = [
            ProviderUnavailable(),
            ProviderReply(json.dumps(self.value), 3, 2),
        ]

        await self.generate(
            max_retries=1,
            retryable_codes=frozenset({"ai_unavailable"}),
        )

        self.assertEqual(self.client.complete.await_count, 2)
        self.assertEqual(self.budget.charged, 18)

        sent = [
            call.kwargs["text"]
            for call in self.client.complete.await_args_list
        ]
        counted = [
            call.args[0]
            for call in self.counter.call_args_list
        ]

        self.assertEqual(sent, counted)
        self.assertEqual(sent[0], sent[1])

    async def test_provider_failure_does_not_invent_unsure(self):
        self.client.complete.side_effect = ProviderUnavailable()

        with self.assertRaises(ServiceError) as caught:
            await self.generate()

        self.assertEqual(caught.exception.code, "ai_unavailable")
        self.client.complete.assert_awaited_once()


    async def test_embedded_links_are_removed_before_provider_call(self):
        self.research = FactResearchResult(
            "Succeeded", [self.source], [],
            evidence=(ResearchEvidence(
                0, 0, 0,
                "Evidence https://example.org/EVIDENCE_SECRET",
            ),),
        )

        self.scrubber.side_effect = lambda text: text.replace(
            "PRIVATE_INPUT",
            "Message https://example.org/INPUT_SECRET",
        )

        await self.generate()

        sent = self.client.complete.await_args.kwargs["text"]
        self.assertNotIn("INPUT_SECRET", sent)
        self.assertNotIn("EVIDENCE_SECRET", sent)
        self.assertNotIn("example.org", sent)
        self.counter.assert_called_once_with(sent)

    async def test_private_summary_is_rejected(self):
        self.value["summary"] = "PRIVATE_INPUT"
        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )

        with self.assertRaises(InvalidModelOutput):
            await self.generate()

        self.assertEqual(self.budget.charged, 5)

    async def test_private_reason_is_rejected(self):
        self.value["reasons"][0]["text"] = "PRIVATE_EVIDENCE"
        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )

        with self.assertRaises(InvalidModelOutput):
            await self.generate()

        self.client.complete.assert_awaited_once()

    async def test_output_scrubber_failure_is_fail_closed(self):
        def scrub(text):
            if text == "Fictional summary":
                raise RuntimeError("PRIVATE_OUTPUT_FAILURE")
            return text

        with self.assertRaises(ServiceError) as caught:
            await self.generate(scrubber=scrub)

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.assertIsNone(caught.exception.__context__)
        self.assertNotIn(
            "PRIVATE_OUTPUT_FAILURE", str(caught.exception)
        )
        self.client.complete.assert_awaited_once()
        self.assertEqual(self.budget.charged, 5)

    async def test_output_url_is_rejected(self):
        self.value["summary"] = "Visit https://example.org/private"
        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )

        with self.assertRaises(InvalidModelOutput):
            await self.generate()

        self.client.complete.assert_awaited_once()


    async def write(self, **overrides):
        fields = json.loads(
            (ROOT / "stub-responses/safe.json").read_text(
                encoding="utf-8"
            )
        )
        options = dict(
            fields=fields,
            input_type="text",
            contract=self.contract,
            research=self.research,
            scrubber=self.scrubber,
            client=self.client,
            prompt=self.prompt,
            budget=self.budget,
            count_input_tokens=self.counter,
            max_evidence=3,
            max_output_tokens=10,
            timeout_seconds=1,
            max_retries=0,
            retryable_codes=frozenset(),
            evidence_is_sufficient=lambda evidence, verdict: True,
            reason_is_supported=lambda reason, evidence: True,
        )
        options.update(overrides)
        return await write_verdict("PRIVATE_INPUT", **options)

    async def test_supported_verdict_assembles_valid_response(self):
        result = await self.write()

        self.assertEqual(result.response["verdict"], "Suspicious")
        self.assertEqual(result.response["category"], "Scam")
        self.assertEqual(result.response["sources"], [self.source])
        self.assertEqual(result.reason_source_indices, ((0,),))
        self.contract.validate(result.response, input_type="text")

    async def test_explicit_unsure_with_null_category_is_valid(self):
        self.value.update(
            verdict="Unsure", category=None, reasons=[]
        )
        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )

        result = await self.write(
            evidence_is_sufficient=lambda evidence, verdict: False
        )

        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertIsNone(result.response["category"])
        self.assertEqual(result.response["sources"], [])
        self.contract.validate(result.response, input_type="text")

    async def test_insufficient_evidence_returns_unsure(self):
        result = await self.write(
            evidence_is_sufficient=lambda evidence, verdict: False
        )
        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertIsNone(result.response["category"])
        self.assertEqual(result.response["confidence"], 0)
        self.assertEqual(result.response["reasons"], [])
        self.assertEqual(result.response["sources"], [])
        self.client.complete.assert_awaited_once()
        self.assertEqual(result.status, "Succeeded")
        self.assertEqual(
            result.response["agents"]["verdictWriter"],
            "Succeeded",
        )

    async def test_unsupported_reason_returns_unsure(self):
        result = await self.write(
            reason_is_supported=lambda reason, evidence: False
        )
        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertEqual(result.response["reasons"], [])
        self.assertEqual(result.response["sources"], [])
        self.assertEqual(result.response["confidence"], 0)

    async def test_non_unsure_null_category_is_rejected(self):
        self.value["category"] = None
        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )

        with self.assertRaises(InvalidModelOutput):
            await self.write()

    async def test_invalid_policy_blocks_provider(self):
        with self.assertRaises(ServiceError) as caught:
            await self.write(reason_is_supported=None)

        self.assertEqual(caught.exception.code, "internal_error")
        self.client.complete.assert_not_called()
        self.assertEqual(self.budget.charged, 0)


    async def test_empty_evidence_cannot_approve_non_unsure(self):
        self.value.update(reasons=[])

        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )

        research = FactResearchResult(
            "Succeeded", [], [], evidence=()
        )

        result = await self.write(research=research)

        self.client.complete.assert_not_awaited()
        self.assertEqual(self.budget.charged, 0)
        self.assertEqual(result.status, "Skipped")
        self.assertEqual(
            result.response["agents"]["verdictWriter"],
            "Skipped",
        )

        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertIsNone(result.response["category"])
        self.assertEqual(result.response["confidence"], 0)
        self.assertEqual(result.response["sources"], [])

    async def test_empty_evidence_allows_explicit_unsure(self):
        self.value.update(
            verdict="Unsure", category=None, reasons=[]
        )
        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )

        research = FactResearchResult(
            "Succeeded", [], [], evidence=()
        )

        result = await self.write(
            research=research,
            evidence_is_sufficient=lambda evidence, verdict: False,
        )

        self.assertEqual(result.response["verdict"], "Unsure")
        self.assertIsNone(result.response["category"])
        self.assertEqual(result.response["sources"], [])
        self.contract.validate(result.response, input_type="text")


    async def test_policy_deadline_prevents_late_success(self):
        def slow_policy(evidence, verdict):
            time.sleep(0.25)
            return True

        with self.assertRaises(ServiceError) as caught:
            await self.write(
                timeout_seconds=0.2,
                evidence_is_sufficient=slow_policy,
            )

        self.assertEqual(caught.exception.code, "ai_timeout")
        self.client.complete.assert_awaited_once()
        self.assertEqual(self.budget.charged, 5)

    async def test_provider_timeout_prevents_final_response(self):
        async def blocked_provider(**kwargs):
            await asyncio.Event().wait()

        self.client.complete.side_effect = blocked_provider
        policy = Mock(return_value=True)

        with self.assertRaises(ServiceError) as caught:
            await self.write(
                timeout_seconds=0.2,
                evidence_is_sufficient=policy,
            )

        self.assertEqual(caught.exception.code, "ai_timeout")
        self.client.complete.assert_awaited_once()
        policy.assert_not_called()

    async def test_invalid_timeout_blocks_provider(self):
        for timeout in (0, -1, True, float("inf"), float("nan")):
            with self.subTest(timeout=timeout):
                with self.assertRaises(ServiceError) as caught:
                    await self.write(timeout_seconds=timeout)

                self.assertEqual(
                    caught.exception.code, "internal_error"
                )

        self.client.complete.assert_not_called()
        self.assertEqual(self.budget.charged, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
