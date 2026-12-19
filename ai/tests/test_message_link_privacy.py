"""Verify the actual provider/counter inputs exclude local URL tokens."""

import json
import unittest
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import LlmClient, ProviderReply, ProviderUnavailable
from rasid_ai.message_analyzer import analyze_message
from rasid_ai.token_budget import ScanTokenBudget


class MessageLinkPrivacyTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.url = (
            "https://example.org/account/FICTIONAL_PATH"
            "?token=FICTIONAL_QUERY#part"
        )
        self.content = "Fictional claim. " + self.url
        self.counter = Mock(return_value=3)
        self.client = AsyncMock(spec=LlmClient)
        self.client.complete.return_value = ProviderReply(
            json.dumps({
                "claims": ["Fictional claim."],
                "links": [],
                "entities": [],
            }),
            3, 2,
        )

    async def analyze(self, **overrides):
        values = dict(
            phone_extractor=lambda text: [],
            scrubber=lambda text: text,
            client=self.client,
            prompt="Fictional extraction instructions.",
            budget=ScanTokenBudget(100),
            count_input_tokens=self.counter,
            max_output_tokens=10,
            timeout_seconds=1,
            max_retries=0,
            retryable_codes=frozenset(),
        )
        values.update(overrides)
        return await analyze_message(self.content, **values)

    def assert_private_inputs(self):
        self.assertGreater(self.client.complete.await_count, 0)
        for sent in self.client.complete.await_args_list:
            text = sent.kwargs["text"]
            for sentinel in (
                self.url, "example.org",
                "FICTIONAL_PATH", "FICTIONAL_QUERY",
            ):
                self.assertNotIn(sentinel, text)
        self.assertEqual(
            [call.args[0] for call in self.counter.call_args_list],
            [
                call.kwargs["text"]
                for call in self.client.complete.await_args_list
            ],
        )

    async def test_local_links_survive_without_reaching_provider_or_counter(self):
        result = await self.analyze()
        self.assertEqual(result.status, "Succeeded")
        self.assertEqual(
            result.extracted["links"], [self.url.split("#")[0]]
        )
        self.assert_private_inputs()
        self.assertNotIn(self.url, repr(result))

    async def test_all_links_removed_before_output_is_trimmed(self):
        urls = [
            f"https://example.org/{i}?key=FICTIONAL_QUERY"
            for i in range(8)
        ]
        self.content = "Fictional claim. " + " ".join(urls)
        result = await self.analyze()
        self.assertEqual(result.extracted["links"], urls[:5])
        self.assert_private_inputs()

    async def test_scrubber_returning_original_text_still_cannot_send_urls(self):
        scrubber = Mock(return_value=self.content)
        await self.analyze(scrubber=scrubber)
        scrubber.assert_called_once_with(self.content)
        self.assert_private_inputs()

    async def test_invented_model_link_is_rejected_and_local_links_preserved(self):
        self.client.complete.return_value = ProviderReply(
            json.dumps({
                "claims": [], "links": [self.url], "entities": [],
            }),
            3, 2,
        )
        result = await self.analyze()
        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "internal_error")
        self.assertEqual(
            result.extracted["links"], [self.url.split("#")[0]]
        )
        self.assert_private_inputs()

    async def test_provider_failure_preserves_local_links(self):
        self.client.complete.side_effect = ProviderUnavailable()
        result = await self.analyze()
        self.assertEqual(result.status, "Failed")
        self.assertEqual(
            result.extracted["links"], [self.url.split("#")[0]]
        )
        self.assert_private_inputs()

    async def test_retry_still_uses_url_free_inputs(self):
        reply = self.client.complete.return_value
        self.client.complete.side_effect = [ProviderUnavailable(), reply]
        result = await self.analyze(
            max_retries=1,
            retryable_codes=frozenset({"ai_unavailable"}),
        )
        self.assertEqual(result.status, "Succeeded")
        self.assertEqual(self.client.complete.await_count, 2)
        self.assert_private_inputs()

    async def test_failed_scrub_prevents_counter_and_provider_calls(self):
        with self.assertRaises(ServiceError) as caught:
            await self.analyze(scrubber=None)
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.counter.assert_not_called()
        self.client.complete.assert_not_called()

    async def test_malformed_local_url_prevents_provider_call(self):
        self.content = "Fictional claim. https://example.org:bad/path"
        result = await self.analyze()
        self.assertEqual(result.status, "Failed")
        self.counter.assert_not_called()
        self.client.complete.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
