"""Verify the interim Backend-proposed Unicode restriction."""

import unittest
from unittest.mock import Mock, AsyncMock

from rasid_ai.errors import ServiceError
from rasid_ai.pii_gate import scrub_text
from rasid_ai.unicode_privacy import (
    BLOCKED_MARKS,
    reject_invisible_marks,
)
from rasid_ai.llm_adapter import generate_text
from rasid_ai.token_budget import ScanTokenBudget


EXPECTED_CODES = {
    0x00AD, 0x061C,
    0x200B, 0x200C, 0x200D, 0x200E, 0x200F,
    0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
    0x2060, 0x2061, 0x2062, 0x2063, 0x2064,
    0x2066, 0x2067, 0x2068, 0x2069,
    0xFEFF,
}

SAMPLES = (
    "Phone 01000000000",
    "رقم الهاتف 01000000000",
    "International phone +201000000000",
    "رقم دولي +201000000000",
    "Email synthetic@example.com",
    "البريد synthetic@example.com",
    "National ID 29901011234567",
    "الرقم القومي 29901011234567",
    "Card 4111111111111111",
    "رقم البطاقة 4111111111111111",
    "Ordinary English text",
    "نص عربي عادي",
    "Rasid اختبار",
)


class UnicodePrivacyTests(unittest.IsolatedAsyncioTestCase):

    def test_exact_backend_character_set(self):
        self.assertEqual(
            {ord(mark) for mark in BLOCKED_MARKS},
            EXPECTED_CODES,
        )

    def test_clean_multilingual_text_is_unchanged(self):
        for sample in SAMPLES:
            scrubber = Mock(return_value=sample)
            self.assertEqual(scrub_text(sample, scrubber), sample)
            scrubber.assert_called_once_with(sample)

    def test_all_marks_and_positions_fail_closed(self):
        for code in sorted(EXPECTED_CODES):
            mark = chr(code)

            for sample in SAMPLES:
                for position in range(len(sample) + 1):
                    text = (
                        sample[:position]
                        + mark
                        + sample[position:]
                    )

                    with self.subTest(
                        code=hex(code), position=position
                    ):
                        scrubber = Mock(return_value=text)

                        with self.assertRaises(ServiceError) as error:
                            scrub_text(text, scrubber)

                        self.assertEqual(
                            error.exception.code,
                            "pii_scrub_failed",
                        )
                        scrubber.assert_not_called()

    def test_affected_scrubber_output_is_rejected(self):
        for code in EXPECTED_CODES:
            scrubber = Mock(
                return_value="synthetic" + chr(code)
            )

            with self.assertRaises(ServiceError) as error:
                scrub_text("ordinary text", scrubber)

            self.assertEqual(
                error.exception.code,
                "pii_scrub_failed",
            )

    async def test_external_llm_is_never_called(self):
        for code in EXPECTED_CODES:
            client = Mock()
            client.complete = AsyncMock()
            counter = Mock(return_value=10)
            scrubber = Mock()
            budget = ScanTokenBudget(100)

            with self.assertRaises(ServiceError) as error:
                await generate_text(
                    "Rasid " + chr(code) + "اختبار",
                    scrubber=scrubber,
                    client=client,
                    budget=budget,
                    count_input_tokens=counter,
                    max_output_tokens=10,
                    timeout_seconds=5,
                )

            self.assertEqual(
                error.exception.code,
                "pii_scrub_failed",
            )
            client.complete.assert_not_awaited()
            counter.assert_not_called()
            scrubber.assert_not_called()
            self.assertEqual(budget.charged, 0)


if __name__ == "__main__":
    unittest.main()
