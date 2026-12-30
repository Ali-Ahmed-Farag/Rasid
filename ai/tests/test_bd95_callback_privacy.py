"""Verify that configured pipeline callbacks receive scrubbed text."""

import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from rasid_ai.shared_pii import SharedPii
from rasid_ai.pii_gate import is_trusted_shared_scrubber
from rasid_ai.offline_executors import build_offline_executors
from rasid_ai.offline_adapters import offline_message, offline_writer
from rasid_ai.response_contract import ResponseContract
from rasid_ai.unicode_privacy import BLOCKED_MARKS


class CallbackPrivacyTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.shared = SharedPii(
            Path("/de/contracts/pii/patterns.json")
        )
        self.contract = ResponseContract(
            Path("/app/openapi.yaml")
        )

    def test_fake_bound_method_is_not_trusted(self):
        fake = Mock()
        fake.__self__ = self.shared
        self.assertFalse(is_trusted_shared_scrubber(fake))

    async def test_callbacks_receive_scrubbed_content(self):
        for prefix in (
            "Contact ",
            "تواصل عبر ",
            "ابعتلي على ",
            "Rasid تواصل ",
        ):
            for mark in BLOCKED_MARKS:
                raw = prefix + "synthetic" + mark + "@example.com"
                expected = prefix + "[EMAIL]"

                message = AsyncMock(wraps=offline_message)
                writer = AsyncMock(wraps=offline_writer)

                with patch(
                    "rasid_ai.offline_executors.offline_message",
                    message,
                ), patch(
                    "rasid_ai.offline_executors.offline_writer",
                    writer,
                ), patch(
                    "rasid_ai.offline_executors.runtime_ocr",
                    AsyncMock(return_value=raw),
                ):
                    executors = build_offline_executors(
                        contract=self.contract,
                        token_limit=100,
                        scrubber=self.shared.scrub,
                    )

                    await executors.text(raw)
                    result = await executors.image(b"synthetic")

                self.assertEqual(message.await_count, 2)
                self.assertEqual(writer.await_count, 2)

                for callback in (message, writer):
                    for call in callback.await_args_list:
                        self.assertEqual(call.args[0], expected)

                self.assertEqual(result["ocrText"], raw)


if __name__ == "__main__":
    unittest.main()
