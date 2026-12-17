"""Verify the offline provider substitute and gated integration."""

import unittest

from rasid_ai.llm_adapter import ProviderReply, ProviderUnavailable
from rasid_ai.llm_retries import generate_with_retries
from rasid_ai.stub_llm import StubLlmClient
from rasid_ai.token_budget import ScanTokenBudget


class StubLlmTests(unittest.IsolatedAsyncioTestCase):
    async def test_scripted_replies_preserve_order(self):
        first = ProviderReply("Fictional first", 3, 2)
        second = ProviderReply("Fictional second", 3, 2)
        client = StubLlmClient([first, second])
        self.assertEqual(
            await client.complete(text="fictional", max_output_tokens=10),
            first,
        )
        self.assertEqual(
            await client.complete(text="fictional", max_output_tokens=10),
            second,
        )
        self.assertEqual(client.call_count, 2)

    async def test_exhausted_script_does_not_fabricate_a_reply(self):
        client = StubLlmClient([])
        with self.assertRaises(ProviderUnavailable):
            await client.complete(text="fictional", max_output_tokens=10)

    async def test_scripted_failure_can_be_followed_by_success(self):
        client = StubLlmClient([
            ProviderUnavailable(),
            ProviderReply("Fictional answer", 3, 2),
        ])
        budget = ScanTokenBudget(100)
        result = await generate_with_retries(
            "fictional-private-input",
            scrubber=lambda text: "fictional-cleaned",
            client=client,
            budget=budget,
            count_input_tokens=lambda text: 3,
            max_output_tokens=10,
            timeout_seconds=1,
            max_retries=1,
            retryable_codes=frozenset({"ai_unavailable"}),
        )
        self.assertEqual(result, "Fictional answer")
        self.assertEqual(client.call_count, 2)
        self.assertEqual(budget.charged, 18)

    async def test_request_text_is_not_retained(self):
        client = StubLlmClient([ProviderReply("Fictional answer", 3, 2)])
        private = "fictional-private-input-sentinel"
        await client.complete(text=private, max_output_tokens=10)
        self.assertNotIn(private, repr(vars(client)))
        self.assertEqual(repr(client), "<StubLlmClient offline>")

    async def test_invalid_script_is_rejected(self):
        with self.assertRaises(ValueError):
            StubLlmClient(["fictional-invalid-script-entry"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
