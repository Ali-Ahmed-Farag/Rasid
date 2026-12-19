"""Verify message-agent isolation and privacy with fictional substitutes."""

import asyncio
import json
import time
import unittest
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.llm_adapter import LlmClient, ProviderReply, ProviderUnavailable
from rasid_ai.message_analyzer import analyze_message
from rasid_ai.token_budget import ScanTokenBudget, TokenBudgetExceeded


class MessageAnalyzerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.private = "PRIVATE_PHONE_FIXTURE"
        self.content = "Fictional claim. " + self.private
        self.cleaned = "Fictional claim. [PHONE]"
        self.client = AsyncMock(spec=LlmClient)
        self.client.complete.return_value = ProviderReply(
            json.dumps({
                "claims": ["Fictional claim."],
                "links": [],
                "entities": [],
            }),
            3, 2,
        )
        self.counter = Mock(return_value=3)
        self.budget = ScanTokenBudget(100)

    async def analyze(self, **overrides):
        arguments = dict(
            phone_extractor=lambda text: [self.private],
            scrubber=lambda text: self.cleaned,
            client=self.client,
            prompt="Fictional extraction instructions.",
            budget=self.budget,
            count_input_tokens=self.counter,
            max_output_tokens=10,
            timeout_seconds=1,
            max_retries=0,
            retryable_codes=frozenset(),
        )
        arguments.update(overrides)
        return await analyze_message(self.content, **arguments)

    async def test_success_keeps_local_phones_out_of_provider_and_counter(self):
        result = await self.analyze()
        self.assertEqual(result.status, "Succeeded")
        self.assertEqual(result.extracted["claims"], ["Fictional claim."])
        self.assertEqual(result.extracted["phones"], [self.private])

        sent = self.client.complete.await_args.kwargs
        self.assertEqual(set(sent), {"text", "max_output_tokens"})
        self.assertEqual(
            json.loads(sent["text"])["untrusted_text"], self.cleaned
        )
        self.assertNotIn(self.private, sent["text"])
        self.counter.assert_called_once_with(sent["text"])
        self.assertEqual(self.budget.charged, 5)
        self.assertEqual(repr(result), "<MessageAnalysis content redacted>")

    async def test_missing_phone_extractor_fails_closed(self):
        with self.assertRaises(ServiceError) as caught:
            await self.analyze(phone_extractor=None)
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.complete.assert_not_called()

    async def test_failed_scrub_is_not_isolated_as_agent_failure(self):
        with self.assertRaises(ServiceError) as caught:
            await self.analyze(scrubber=None)
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.complete.assert_not_called()

    async def test_known_phone_remaining_in_text_prevents_call(self):
        with self.assertRaises(ServiceError) as caught:
            await self.analyze(scrubber=lambda text: text)
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.complete.assert_not_called()

    async def test_provider_failure_is_isolated(self):
        self.client.complete.side_effect = ProviderUnavailable()
        result = await self.analyze()
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_unavailable")
        self.assertEqual(result.extracted["claims"], [])

    async def test_fabricated_extraction_is_a_service_error(self):
        self.client.complete.return_value = ProviderReply(
            json.dumps({
                "claims": ["Fictional invented claim"],
                "links": [],
                "entities": [],
            }),
            3, 2,
        )
        with self.assertRaises(InvalidModelOutput) as caught:
            await self.analyze()
        self.assertEqual(caught.exception.code, "internal_error")
        self.client.complete.assert_awaited_once()

    async def test_cancellation_is_preserved(self):
        self.client.complete.side_effect = asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await self.analyze()
        self.assertEqual(self.budget.charged, 13)


    async def test_phone_extractor_failure_stops_processing(self):
        extractor = Mock(
            side_effect=RuntimeError("fictional-private-extractor-sentinel")
        )
        with self.assertRaises(ServiceError) as caught:
            await self.analyze(phone_extractor=extractor)
        self.assertEqual(str(caught.exception), "pii_scrub_failed")
        self.assertIsNone(caught.exception.__context__)
        self.counter.assert_not_called()
        self.client.complete.assert_not_called()

    async def test_invalid_local_phone_results_fail_closed(self):
        for value in (None, "fictional", [42], ["fictional-absent-phone"]):
            with self.subTest(value=value):
                with self.assertRaises(ServiceError) as caught:
                    await self.analyze(
                        phone_extractor=lambda text, result=value: result
                    )
                self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.complete.assert_not_called()

    async def test_local_phone_output_is_limited_to_five(self):
        phones = [f"PRIVATE_PHONE_FIXTURE_{index}" for index in range(7)]
        self.content = "Fictional claim. " + " ".join(phones)
        result = await self.analyze(
            phone_extractor=lambda text: phones,
            scrubber=lambda text: "Fictional claim.",
        )
        self.assertEqual(result.status, "Succeeded")
        self.assertEqual(result.extracted["phones"], phones[:5])

    async def test_all_local_phones_are_checked_before_trimming(self):
        phones = [f"PRIVATE_PHONE_FIXTURE_{index}" for index in range(7)]
        self.content = "Fictional claim. " + " ".join(phones)
        with self.assertRaises(ServiceError) as caught:
            await self.analyze(
                phone_extractor=lambda text: phones,
                scrubber=lambda text: "Fictional claim. " + phones[6],
            )
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.complete.assert_not_called()

    async def test_budget_exhaustion_is_not_hidden_as_agent_failure(self):
        with self.assertRaises(TokenBudgetExceeded):
            await self.analyze(budget=ScanTokenBudget(12))
        self.client.complete.assert_not_called()

    async def test_phone_extraction_time_counts_toward_deadline(self):
        def slow_extractor(text):
            time.sleep(0.02)
            return [self.private]

        result = await self.analyze(
            phone_extractor=slow_extractor, timeout_seconds=0.005
        )
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "ai_timeout")
        self.client.complete.assert_not_called()
        self.assertEqual(self.budget.charged, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
