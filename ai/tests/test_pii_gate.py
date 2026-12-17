"""Verify fail-closed behavior using fictional scrubber substitutes."""

import unittest
from unittest.mock import Mock

from rasid_ai.errors import ServiceError
from rasid_ai.pii_gate import scrub_text


class PiiGateTests(unittest.TestCase):
    def assert_processing_stops(self, scrubber, text="fictional-input"):
        downstream = Mock()

        with self.assertRaises(ServiceError) as caught:
            cleaned = scrub_text(text, scrubber)
            downstream(cleaned)

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.assertIsNone(caught.exception.__context__)
        downstream.assert_not_called()
        return caught.exception

    def test_missing_scrubber_stops_processing(self):
        self.assert_processing_stops(None)

    def test_scrubber_exception_stops_processing_without_chaining(self):
        sentinel = "fictional-private-error-sentinel"
        scrubber = Mock(side_effect=RuntimeError(sentinel))

        error = self.assert_processing_stops(scrubber)

        scrubber.assert_called_once_with("fictional-input")
        self.assertNotIn(sentinel, str(error))
        self.assertNotIn(sentinel, repr(error))

    def test_invalid_results_stop_processing(self):
        for result in (None, False, 42, b"fictional", {}, []):
            with self.subTest(result_type=type(result).__name__):
                self.assert_processing_stops(Mock(return_value=result))

    def test_invalid_input_does_not_call_scrubber(self):
        scrubber = Mock()
        self.assert_processing_stops(scrubber, text=None)
        scrubber.assert_not_called()

    def test_only_scrubber_output_reaches_next_step(self):
        scrubber = Mock(return_value="fictional-cleaned")
        downstream = Mock()

        downstream(scrub_text("fictional-input", scrubber))

        scrubber.assert_called_once_with("fictional-input")
        downstream.assert_called_once_with("fictional-cleaned")

    def test_empty_scrubbed_output_is_preserved(self):
        self.assertEqual(scrub_text("fictional-input", lambda text: ""), "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
