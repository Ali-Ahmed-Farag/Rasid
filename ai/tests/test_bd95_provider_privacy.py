"""Verify BD-95 privacy at the LLM provider boundary."""

import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import (
    LlmClient,
    ProviderReply,
    generate_text,
)
from rasid_ai.message_analyzer import analyze_message
from rasid_ai.shared_pii import SharedPii
from rasid_ai.token_budget import ScanTokenBudget
from rasid_ai.unicode_privacy import BLOCKED_MARKS


class BD95ProviderPrivacyTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.shared = SharedPii(
            Path("/de/contracts/pii/patterns.json")
        )
        self.client = AsyncMock(spec=LlmClient)
        self.client.complete.return_value = ProviderReply(
            "Fictional response", 3, 2
        )
        self.counter = Mock(return_value=3)

    async def generate(self, content):
        return await generate_text(
            content,
            scrubber=self.shared.scrub,
            client=self.client,
            budget=ScanTokenBudget(100),
            count_input_tokens=self.counter,
            max_output_tokens=10,
            timeout_seconds=2,
        )

    async def test_multilingual_marked_pii_never_reaches_llm(self):
        for prefix in (
            "Contact ",
            "تواصل عبر ",
            "ابعتلي على ",
            "Rasid تواصل ",
        ):
            for mark in BLOCKED_MARKS:
                for private, placeholder in (
                    (
                        "synthetic" + mark + "@example.com",
                        "[EMAIL]",
                    ),
                    (
                        "01000" + mark + "000000",
                        "[PHONE]",
                    ),
                ):
                    self.client.reset_mock()
                    self.counter.reset_mock()

                    content = mark + prefix + private
                    expected = mark + prefix + placeholder

                    await self.generate(content)

                    sent = self.client.complete.await_args.kwargs
                    self.assertEqual(sent["text"], expected)
                    self.assertNotIn(private, sent["text"])
                    self.counter.assert_called_once_with(expected)
                    self.client.complete.assert_awaited_once()

    async def test_marked_non_pii_reaches_provider(self):
        for mark in BLOCKED_MARKS:
            content = mark + "Rasid رسالة عادية" + mark

            await self.generate(content)

            self.assertEqual(
                self.client.complete.await_args.kwargs["text"],
                content,
            )

    async def test_shared_failure_blocks_provider_and_counter(self):
        self.shared._scrub = Mock(
            side_effect=RuntimeError("private-sentinel")
        )

        with self.assertRaises(ServiceError) as caught:
            await self.generate(
                "synthetic\u200e@example.com"
            )

        self.assertEqual(
            caught.exception.code,
            "pii_scrub_failed",
        )
        self.client.complete.assert_not_called()
        self.counter.assert_not_called()

    async def test_message_analyzer_uses_shared_pii(self):
        self.client.complete.return_value = ProviderReply(
            json.dumps({
                "claims": [],
                "links": [],
                "entities": [],
            }),
            3, 2,
        )

        for prefix in (
            "Contact ",
            "تواصل عبر ",
            "ابعتلي على ",
            "Rasid تواصل ",
        ):
            for mark in BLOCKED_MARKS:
                self.client.reset_mock()

                content = (
                    mark + prefix
                    + "synthetic" + mark + "@example.com"
                )

                result = await analyze_message(
                    content,
                    phone_extractor=lambda text: [],
                    scrubber=self.shared.scrub,
                    client=self.client,
                    prompt="Fictional extraction instructions.",
                    budget=ScanTokenBudget(100),
                    count_input_tokens=self.counter,
                    max_output_tokens=10,
                    timeout_seconds=2,
                    max_retries=0,
                    retryable_codes=frozenset(),
                )

                self.assertEqual(result.status, "Succeeded")

                sent = self.client.complete.await_args.kwargs
                payload = json.loads(sent["text"])

                self.assertEqual(
                    payload["untrusted_text"],
                    mark + prefix + "[EMAIL]",
                )
                self.assertNotIn("example.com", sent["text"])
                self.client.complete.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
