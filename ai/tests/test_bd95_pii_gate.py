"""Verify trusted BD-95 integration and conservative fallback."""

import unittest
from pathlib import Path
from unittest.mock import Mock

from rasid_ai.errors import ServiceError
from rasid_ai.pii_gate import scrub_text
from rasid_ai.shared_pii import SharedPii
from rasid_ai.unicode_privacy import BLOCKED_MARKS


CONTRACTS = Path("/de/contracts/pii")


class BD95PiiGateTests(unittest.TestCase):

    def setUp(self):
        self.shared = SharedPii(CONTRACTS / "patterns.json")

    def test_trusted_scrubber_redacts_marked_pii(self):
        for prefix in (
            "Contact ",
            "تواصل عبر ",
            "ابعتلي على ",
            "Rasid تواصل ",
        ):
            for mark in BLOCKED_MARKS:
                with self.subTest(codepoint=ord(mark)):
                    text = prefix + "synthetic" + mark + "@example.com"
                    self.assertEqual(
                        scrub_text(text, self.shared.scrub),
                        prefix + "[EMAIL]",
                    )

    def test_trusted_scrubber_preserves_non_pii(self):
        for sample in (
            "Ordinary message",
            "رسالة عادية",
            "عامل ايه",
            "Rasid رسالة عادية",
        ):
            for mark in BLOCKED_MARKS:
                text = mark + sample + mark
                self.assertEqual(
                    scrub_text(text, self.shared.scrub),
                    text,
                )

    def test_unverified_scrubber_remains_blocked(self):
        for mark in BLOCKED_MARKS:
            scrubber = Mock(return_value="safe")

            with self.assertRaises(ServiceError) as caught:
                scrub_text("Message" + mark, scrubber)

            self.assertEqual(
                caught.exception.code,
                "pii_scrub_failed",
            )
            scrubber.assert_not_called()

    def test_missing_scrubber_fails_closed(self):
        with self.assertRaises(ServiceError) as caught:
            scrub_text("Message", None)

        self.assertEqual(
            caught.exception.code,
            "pii_scrub_failed",
        )

    def test_trusted_scrubber_failure_is_sanitized(self):
        self.shared._scrub = Mock(
            side_effect=RuntimeError("private-sentinel")
        )

        with self.assertRaises(ServiceError) as caught:
            scrub_text("Message\u200e", self.shared.scrub)

        self.assertEqual(
            caught.exception.code,
            "pii_scrub_failed",
        )
        self.assertNotIn(
            "private-sentinel",
            str(caught.exception),
        )

    def test_trusted_scrubber_invalid_result_fails_closed(self):
        self.shared._scrub = Mock(return_value=None)

        with self.assertRaises(ServiceError) as caught:
            scrub_text("Message\u200f", self.shared.scrub)

        self.assertEqual(
            caught.exception.code,
            "pii_scrub_failed",
        )


if __name__ == "__main__":
    unittest.main()
