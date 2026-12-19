"""Verify historical prompt identity and the current local-link draft path."""

import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import LlmClient, ProviderReply
from rasid_ai.message_analyzer import analyze_message
from rasid_ai.message_prompt import PROMPT_VERSION, load_message_prompt
from rasid_ai.prompt_registry import verify_prompt_registry
from rasid_ai.token_budget import ScanTokenBudget

ROOT = Path(__file__).resolve().parents[1]
V1_HASH = "32193997b3506ca818b6e6cc3453d3cf5da755fcbe0e3ef2eabfc4e976fa9bfd"
V2_HASH = "04a0a1a5d68d58b50613af9f4e1018885be0a27c16be003203eac5e917df6f90"


class MessagePromptVersionTests(unittest.TestCase):
    def test_both_prompt_versions_keep_their_reviewed_hashes(self):
        prompts = verify_prompt_registry(ROOT / "prompts")
        self.assertEqual(PROMPT_VERSION, "message-analyzer-v2")
        for version, expected in (
            ("message-analyzer-v1", V1_HASH),
            ("message-analyzer-v2", V2_HASH),
        ):
            with self.subTest(version=version):
                self.assertEqual(
                    hashlib.sha256(
                        prompts[version].encode("utf-8")
                    ).hexdigest(),
                    expected,
                )
        self.assertNotEqual(
            prompts["message-analyzer-v1"],
            prompts["message-analyzer-v2"],
        )

    def test_previous_file_cannot_be_loaded_as_the_current_prompt(self):
        with self.assertRaises(ServiceError) as caught:
            load_message_prompt(ROOT / "prompts/message-analyzer/v1.txt")
        self.assertEqual(caught.exception.code, "internal_error")


class MessagePromptV2ClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_registered_v2_reaches_client_and_counter_with_local_links(self):
        prompt = load_message_prompt(
            ROOT / "prompts/message-analyzer/v2.txt"
        )
        client = AsyncMock(spec=LlmClient)
        client.complete.return_value = ProviderReply(
            json.dumps({
                "claims": ["Fictional claim."],
                "links": [],
                "entities": [],
            }),
            3, 2,
        )
        counter = Mock(return_value=3)
        url = "https://example.org/FICTIONAL_PATH?token=FICTIONAL_QUERY"

        result = await analyze_message(
            "Fictional claim. " + url,
            phone_extractor=lambda text: [],
            scrubber=lambda text: text,
            client=client,
            prompt=prompt,
            budget=ScanTokenBudget(100),
            count_input_tokens=counter,
            max_output_tokens=10,
            timeout_seconds=1,
            max_retries=0,
            retryable_codes=frozenset(),
        )

        self.assertEqual(result.status, "Succeeded")
        self.assertEqual(result.extracted["links"], [url])
        client.complete.assert_awaited_once()
        sent = client.complete.await_args.kwargs["text"]
        self.assertEqual(json.loads(sent)["instructions"], prompt)
        self.assertNotIn("FICTIONAL_PATH", sent)
        self.assertNotIn("FICTIONAL_QUERY", sent)
        counter.assert_called_once_with(sent)


if __name__ == "__main__":
    unittest.main(verbosity=2)
