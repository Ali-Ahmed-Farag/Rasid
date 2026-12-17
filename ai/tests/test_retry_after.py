"""Verify safe Retry-After normalization."""

import unittest

from rasid_ai.retry_after import clean_retry_after


class RetryAfterTests(unittest.TestCase):
    def test_delay_seconds_are_canonicalized(self):
        self.assertEqual(clean_retry_after("0030"), "30")
        self.assertEqual(clean_retry_after("0"), "0")

    def test_http_date_is_preserved(self):
        value = "Wed, 21 Oct 2015 07:28:00 GMT"
        self.assertEqual(clean_retry_after(value), value)

    def test_invalid_or_control_character_values_are_excluded(self):
        for value in (
            None, "", "-1", "1.5", "fictional-private-sentinel",
            "30\r\nfictional-header", "30\t", "x" * 129,
        ):
            with self.subTest(value=value):
                self.assertIsNone(clean_retry_after(value))


if __name__ == "__main__":
    unittest.main(verbosity=2)
