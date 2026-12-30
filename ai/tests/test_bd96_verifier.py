"""Verify expected-failure handling and strict version enforcement."""

import io
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from rasid_ai.errors import ServiceError
from rasid_ai.shared_pii import SharedPii
from scripts.verify_shared_pii import verify_case


class ExpectedFailureTests(unittest.TestCase):

    def setUp(self):
        self.shared = SharedPii("/de/contracts/pii/patterns.json")

    def fixture(self):
        return {
            "id": "synthetic-failure",
            "input": "ID:123456789XYZ",
            "expected": "",
            "expectFailure": True,
        }

    def test_real_canonical_failure(self):
        self.assertTrue(
            verify_case(self.fixture(), self.shared.scrub)
        )

    def test_success_cannot_satisfy_expected_failure(self):
        case = self.fixture()
        case["input"] = "ordinary synthetic message"
        case["expected"] = case["input"]

        self.assertFalse(
            verify_case(case, self.shared.scrub)
        )

    def test_wrong_error_rejected(self):
        with patch(
            "scripts.verify_shared_pii.scrub_text",
            side_effect=ServiceError("internal_error"),
        ):
            self.assertFalse(
                verify_case(self.fixture(), self.shared.scrub)
            )

    def test_unexpected_exception_rejected(self):
        with patch(
            "scripts.verify_shared_pii.scrub_text",
            side_effect=RuntimeError("synthetic-private-value"),
        ):
            self.assertFalse(
                verify_case(self.fixture(), self.shared.scrub)
            )

    def test_invalid_failure_flags(self):
        for value in (1, 0, "true", "false", None, [], {}):
            with self.subTest(value=value):
                case = self.fixture()
                case["expectFailure"] = value
                self.assertFalse(
                    verify_case(case, self.shared.scrub)
                )

    def test_unexpected_scrub_failure(self):
        case = self.fixture()
        case["expectFailure"] = False

        self.assertFalse(
            verify_case(case, self.shared.scrub)
        )

    def test_ordinary_case(self):
        self.assertTrue(
            verify_case({
                "input": "ordinary message",
                "expected": "ordinary message",
            }, self.shared.scrub)
        )

    def test_no_sensitive_output(self):
        output = io.StringIO()

        with redirect_stdout(output), redirect_stderr(output):
            result = verify_case(
                self.fixture(),
                self.shared.scrub,
            )

        self.assertTrue(result)
        self.assertEqual(output.getvalue(), "")

    def test_malformed_input_rejected(self):
        for value in (None, 123, [], {}):
            case = self.fixture()
            case["input"] = value
            self.assertFalse(
                verify_case(case, self.shared.scrub)
            )
