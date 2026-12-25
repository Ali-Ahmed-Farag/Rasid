"""Verify the inactive bilingual writer with fictional provider replies."""

import asyncio
import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.fact_researcher import FactResearchResult, ResearchEvidence
from rasid_ai.llm_adapter import (
    LlmClient,
    ProviderReply,
    ProviderUnavailable,
)
from rasid_ai.response_contract import (
    BilingualDraftResponseContract,
    ResponseContract,
)
from rasid_ai.token_budget import ScanTokenBudget, TokenBudgetExceeded
from rasid_ai.verdict_writer import (
    generate_bilingual_verdict,
    generate_verdict,
    write_bilingual_verdict,
)
from rasid_ai.writer_prompt import (
    load_bilingual_writer_prompt,
    load_writer_prompt,
)

ROOT = Path(__file__).resolve().parents[1]
DRAFT = ROOT / "drafts/1.1.0-draft"
PROMPT = ROOT / "prompts/verdict-writer/v2-bilingual-draft.txt"


class BilingualPromptTests(unittest.TestCase):

    def test_registered_bilingual_prompt_loads(self):
        self.assertEqual(
            load_bilingual_writer_prompt(PROMPT),
            PROMPT.read_text(encoding="utf-8"),
        )

    def test_prompt_versions_are_isolated(self):
        with self.assertRaises(ServiceError):
            load_writer_prompt(PROMPT)

        with self.assertRaises(ServiceError):
            load_bilingual_writer_prompt(
                ROOT / "prompts/verdict-writer/v1.txt"
            )

    def test_modified_bilingual_prompt_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "prompts"
            shutil.copytree(ROOT / "prompts", root)
            path = root / "verdict-writer/v2-bilingual-draft.txt"
            path.write_text("Modified instructions.", encoding="utf-8")

            with self.assertRaises(ServiceError):
                load_bilingual_writer_prompt(path)


class BilingualWriterTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.contract = BilingualDraftResponseContract(
            DRAFT / "openapi.yaml"
        )

        self.source = {
            "type": "KnowledgeBase",
            "title": "Fictional source",
            "url": "https://example.org/private-source",
        }

        self.research = FactResearchResult(
            "Succeeded",
            [self.source],
            [],
            evidence=(
                ResearchEvidence(0, 0, 0, "PRIVATE_EVIDENCE"),
            ),
        )

        self.value = {
            "verdict": "Suspicious",
            "category": "Scam",
            "confidence": 0.5,
            "summary": {
                "ar": "ملخص تجريبي",
                "en": "Fictional summary",
            },
            "reasons": [{
                "text": {
                    "ar": "سبب تجريبي",
                    "en": "Fictional reason",
                },
                "evidence_indices": [0],
            }],
        }

        self.client = AsyncMock(spec=LlmClient)
        self.counter = Mock(return_value=3)
        self.budget = ScanTokenBudget(100)

        self.scrubber = Mock(
            side_effect=lambda text: text.replace(
                "PRIVATE_INPUT", "Cleaned input"
            ).replace(
                "PRIVATE_EVIDENCE", "Cleaned evidence"
            ).replace(
                "PRIVATE_OUTPUT", "Cleaned output"
            )
        )

        self.fields = json.loads(
            (DRAFT / "stub-responses/safe.json").read_text(
                encoding="utf-8"
            )
        )

        self.set_reply()

    def set_reply(self):
        self.client.complete.return_value = ProviderReply(
            json.dumps(self.value), 3, 2
        )

    def options(self, **overrides):
        options = dict(
            contract=self.contract,
            research=self.research,
            scrubber=self.scrubber,
            client=self.client,
            prompt_path=PROMPT,
            budget=self.budget,
            count_input_tokens=self.counter,
            max_evidence=3,
            max_output_tokens=10,
            timeout_seconds=1,
            max_retries=0,
            retryable_codes=frozenset(),
        )
        options.update(overrides)
        return options

    async def generate(self, **overrides):
        return await generate_bilingual_verdict(
            "PRIVATE_INPUT", **self.options(**overrides)
        )

    async def write(self, **overrides):
        options = self.options()
        options.update(
            fields=self.fields,
            input_type="text",
            evidence_is_sufficient=lambda evidence, verdict: True,
            reason_is_supported=lambda reason, evidence: True,
        )
        options.update(overrides)

        return await write_bilingual_verdict(
            "PRIVATE_INPUT", **options
        )

    async def test_successful_bilingual_generation(self):
        snapshot, bound = await self.generate()

        self.assertEqual(
            bound.draft.summary.to_dict(),
            self.value["summary"],
        )
        self.assertEqual(
            bound.draft.reasons[0].text.to_dict(),
            self.value["reasons"][0]["text"],
        )
        self.assertEqual(
            snapshot.prompt_evidence()[0]["text"],
            "Cleaned evidence",
        )
        self.assertEqual(self.budget.charged, 5)

    async def test_provider_receives_scrubbed_rendered_prompt(self):
        await self.generate()

        sent = self.client.complete.await_args.kwargs["text"]
        payload = json.loads(sent)

        self.assertEqual(
            payload["instructions"],
            load_bilingual_writer_prompt(PROMPT),
        )
        self.assertEqual(
            payload["untrusted_text"], "Cleaned input"
        )
        self.assertEqual(
            payload["untrusted_evidence"],
            [{
                "evidence_index": 0,
                "text": "Cleaned evidence",
            }],
        )

        self.assertNotIn("PRIVATE_INPUT", sent)
        self.assertNotIn("PRIVATE_EVIDENCE", sent)
        self.assertNotIn("example.org", sent)
        self.counter.assert_called_once_with(sent)

    async def test_active_contract_blocks_bilingual_provider_call(self):
        with self.assertRaises(ServiceError) as caught:
            await self.generate(
                contract=ResponseContract(ROOT / "openapi.yaml")
            )

        self.assertEqual(caught.exception.code, "internal_error")
        self.client.complete.assert_not_called()
        self.counter.assert_not_called()

    async def test_active_writer_rejects_draft_contract(self):
        options = self.options()
        options.pop("prompt_path")
        options["prompt"] = load_writer_prompt(
            ROOT / "prompts/verdict-writer/v1.txt"
        )

        with self.assertRaises(ServiceError):
            await generate_verdict("PRIVATE_INPUT", **options)

        self.client.complete.assert_not_called()

    async def test_wrong_prompt_blocks_provider(self):
        with self.assertRaises(ServiceError):
            await self.generate(
                prompt_path=ROOT / "prompts/verdict-writer/v1.txt"
            )

        self.client.complete.assert_not_called()
        self.counter.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_missing_scrubber_blocks_provider(self):
        with self.assertRaises(ServiceError) as caught:
            await self.generate(scrubber=None)

        self.assertEqual(
            caught.exception.code, "pii_scrub_failed"
        )
        self.client.complete.assert_not_called()
        self.counter.assert_not_called()

    async def test_input_and_evidence_scrub_failure_blocks_provider(self):
        for target in ("PRIVATE_INPUT", "PRIVATE_EVIDENCE"):
            with self.subTest(target=target):
                def scrub(text):
                    if text == target:
                        raise RuntimeError("PRIVATE_FAILURE")
                    return text

                with self.assertRaises(ServiceError) as caught:
                    await self.generate(scrubber=scrub)

                self.assertEqual(
                    caught.exception.code, "pii_scrub_failed"
                )
                self.assertNotIn(
                    "PRIVATE_FAILURE", str(caught.exception)
                )

        self.client.complete.assert_not_called()
        self.counter.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    async def test_all_four_explanation_values_are_scrubbed(self):
        await self.generate()

        checked = [
            call.args[0]
            for call in self.scrubber.call_args_list
        ]

        for language in ("ar", "en"):
            self.assertIn(
                self.value["summary"][language], checked
            )
            self.assertIn(
                self.value["reasons"][0]["text"][language],
                checked,
            )

    async def test_private_output_in_either_language_is_rejected(self):
        original = copy.deepcopy(self.value)

        for field in ("summary", "reason"):
            for language in ("ar", "en"):
                with self.subTest(field=field, language=language):
                    self.value = copy.deepcopy(original)
                    if field == "summary":
                        self.value["summary"][language] = "PRIVATE_OUTPUT"
                    else:
                        self.value["reasons"][0]["text"][language] = (
                            "PRIVATE_OUTPUT"
                        )

                    self.set_reply()

                    with self.assertRaises(InvalidModelOutput):
                        await self.generate()

        self.assertEqual(self.client.complete.await_count, 4)
        self.assertEqual(self.budget.charged, 20)

    async def test_output_scrubber_failure_is_fail_closed(self):
        for language in ("ar", "en"):
            target = self.value["summary"][language]

            def scrub(text):
                if text == target:
                    raise RuntimeError("PRIVATE_OUTPUT_FAILURE")
                return text

            with self.assertRaises(ServiceError) as caught:
                await self.generate(scrubber=scrub)

            self.assertEqual(
                caught.exception.code, "pii_scrub_failed"
            )
            self.assertIsNone(caught.exception.__context__)
            self.assertNotIn(
                "PRIVATE_OUTPUT_FAILURE", str(caught.exception)
            )

        self.assertEqual(self.client.complete.await_count, 2)

    async def test_single_language_reply_is_rejected(self):
        self.value["summary"] = "Single-language summary"
        self.value["reasons"][0]["text"] = "Single-language reason"
        self.set_reply()

        with self.assertRaises(InvalidModelOutput):
            await self.generate()

    async def test_insufficient_budget_blocks_provider(self):
        with self.assertRaises(TokenBudgetExceeded):
            await self.generate(budget=ScanTokenBudget(12))

        self.client.complete.assert_not_called()

    async def test_retry_preserves_rendered_prompt_and_accounting(self):
        self.client.complete.side_effect = [
            ProviderUnavailable(),
            ProviderReply(json.dumps(self.value), 3, 2),
        ]

        await self.generate(
            max_retries=1,
            retryable_codes=frozenset({"ai_unavailable"}),
        )

        sent = [
            call.kwargs["text"]
            for call in self.client.complete.await_args_list
        ]
        counted = [
            call.args[0]
            for call in self.counter.call_args_list
        ]

        self.assertEqual(len(sent), 2)
        self.assertEqual(sent, counted)
        self.assertEqual(sent[0], sent[1])
        self.assertEqual(self.budget.charged, 18)

    async def test_complete_writer_preserves_pairs_and_citations(self):
        support = Mock(return_value=True)
        result = await self.write(reason_is_supported=support)

        self.assertEqual(
            result.response["summary"],
            self.value["summary"],
        )
        self.assertEqual(
            result.response["reasons"],
            [self.value["reasons"][0]["text"]],
        )
        self.assertEqual(
            result.response["sources"], [self.source]
        )
        self.assertEqual(result.reason_source_indices, ((0,),))
        self.assertEqual(support.call_count, 2)

        self.contract.validate(
            result.response, input_type="text"
        )

    async def test_timeout_prevents_response_and_policy_execution(self):
        async def blocked_provider(**kwargs):
            await asyncio.Event().wait()

        self.client.complete.side_effect = blocked_provider
        support = Mock(return_value=True)
        sufficient = Mock(return_value=True)

        with self.assertRaises(ServiceError) as caught:
            await self.write(
                timeout_seconds=0.2,
                reason_is_supported=support,
                evidence_is_sufficient=sufficient,
            )

        self.assertEqual(caught.exception.code, "ai_timeout")
        support.assert_not_called()
        sufficient.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
