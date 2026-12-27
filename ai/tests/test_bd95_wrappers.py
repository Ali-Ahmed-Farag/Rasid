"""Exercise shared PII through local transformations."""

import unittest
from pathlib import Path
from unittest.mock import Mock

from rasid_ai.errors import ServiceError
from rasid_ai.pii_gate import SharedPiiTransform, scrub_text
from rasid_ai.shared_pii import SharedPii
from rasid_ai.unicode_privacy import BLOCKED_MARKS


class BD95WrapperTests(unittest.TestCase):

    def setUp(self):
        self.shared = SharedPii(
            Path("/de/contracts/pii/patterns.json")
        )

    def test_transform_receives_only_scrubbed_content(self):
        for prefix in (
            "Contact ",
            "تواصل عبر ",
            "ابعتلي على ",
            "Rasid تواصل ",
        ):
            for mark in BLOCKED_MARKS:
                transform = Mock(side_effect=lambda text: text)
                wrapper = SharedPiiTransform(
                    self.shared.scrub, transform
                )

                content = (
                    mark + prefix
                    + "synthetic" + mark + "@example.com"
                )

                expected = mark + prefix + "[EMAIL]"

                self.assertEqual(
                    scrub_text(content, wrapper),
                    expected,
                )

                transform.assert_called_once_with(expected)

    def test_untrusted_scrubber_cannot_create_wrapper(self):
        with self.assertRaises(ServiceError):
            SharedPiiTransform(
                lambda text: text,
                lambda text: text,
            )

    def test_transform_output_is_scrubbed_again(self):
        wrapper = SharedPiiTransform(
            self.shared.scrub,
            lambda text: text + " synthetic\u200e@example.com",
        )

        self.assertEqual(
            scrub_text("Message", wrapper),
            "Message [EMAIL]",
        )

    def test_shared_failure_prevents_transform(self):
        transform = Mock()
        wrapper = SharedPiiTransform(
            self.shared.scrub, transform
        )

        self.shared._scrub = Mock(
            side_effect=RuntimeError("private-sentinel")
        )

        with self.assertRaises(ServiceError) as caught:
            scrub_text("Message\u200f", wrapper)

        self.assertEqual(
            caught.exception.code,
            "pii_scrub_failed",
        )
        transform.assert_not_called()

    def test_transform_failure_remains_fail_closed(self):
        wrapper = SharedPiiTransform(
            self.shared.scrub,
            Mock(side_effect=RuntimeError("private-sentinel")),
        )

        with self.assertRaises(ServiceError) as caught:
            scrub_text("Message\u200e", wrapper)

        self.assertEqual(
            caught.exception.code,
            "pii_scrub_failed",
        )


if __name__ == "__main__":
    unittest.main()
