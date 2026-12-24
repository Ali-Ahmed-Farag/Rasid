"""Verify internal service authentication with fictional credentials."""

import unittest

from starlette.requests import Request

from rasid_ai.errors import ServiceError
from rasid_ai.service_auth import require_service_key


class ServiceAuthTests(unittest.TestCase):

    KEY = "fictional-test-service-key"

    def make_request(self, *keys):
        return Request({
            "type": "http",
            "headers": [
                (b"x-service-key", key.encode("ascii"))
                for key in keys
            ],
        })

    def assert_rejected(self, request, expected_key, code):
        with self.assertRaises(ServiceError) as caught:
            require_service_key(
                request,
                expected_key=expected_key,
            )
        self.assertEqual(caught.exception.code, code)
        self.assertNotIn(self.KEY, str(caught.exception))

    def test_correct_key(self):
        require_service_key(
            self.make_request(self.KEY),
            expected_key=self.KEY,
        )

    def test_missing_key(self):
        self.assert_rejected(
            self.make_request(), self.KEY, "unauthorized"
        )

    def test_incorrect_key(self):
        self.assert_rejected(
            self.make_request("incorrect"),
            self.KEY,
            "unauthorized",
        )

    def test_empty_key(self):
        self.assert_rejected(
            self.make_request(""), self.KEY, "unauthorized"
        )

    def test_duplicate_keys(self):
        self.assert_rejected(
            self.make_request(self.KEY, self.KEY),
            self.KEY,
            "unauthorized",
        )

    def test_case_sensitive_key(self):
        self.assert_rejected(
            self.make_request(self.KEY.upper()),
            self.KEY,
            "unauthorized",
        )

    def test_missing_configuration(self):
        self.assert_rejected(
            self.make_request(self.KEY),
            None,
            "ai_unavailable",
        )

    def test_blank_configuration(self):
        for key in ("", " ", "\t"):
            with self.subTest(key=key):
                self.assert_rejected(
                    self.make_request(self.KEY),
                    key,
                    "ai_unavailable",
                )


if __name__ == "__main__":
    unittest.main(verbosity=2)
