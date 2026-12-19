"""Verify provider error headers and privacy through fixture HTTP routes."""

import io
import json
import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import uuid4

from fastapi.testclient import TestClient

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import LlmClient, ProviderRateLimited
from rasid_ai.llm_retries import generate_with_retries
from rasid_ai.logging_policy import RequestMetadataFormatter
from rasid_ai.token_budget import ScanTokenBudget
from test_contract import component_validator


class LlmHttpTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        config = Path(directory.name) / "embeddings.json"
        config.write_text(json.dumps({
            "modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional-test-model", "vectorSize": 3
        }), encoding="utf-8")

        self.output = io.StringIO()
        logger = logging.Logger("llm-http-fixture", logging.INFO)
        logger.propagate = False
        handler = logging.StreamHandler(self.output)
        handler.setFormatter(RequestMetadataFormatter("test-version"))
        logger.addHandler(handler)
        self.addCleanup(handler.close)

        self.client_stub = AsyncMock(spec=LlmClient)
        self.failure = ProviderRateLimited()
        self.private = "fictional-private-input-sentinel"

        self.app = create_app(
            config,
            lambda settings: RuntimeState(3),
            version="test-version",
            request_logger=logger,
        )

        async def fixture_analysis():
            if isinstance(self.failure, ServiceError):
                raise self.failure

            self.client_stub.complete.side_effect = self.failure
            return await generate_with_retries(
                self.private,
                scrubber=lambda text: "fictional-cleaned",
                client=self.client_stub,
                budget=ScanTokenBudget(100),
                count_input_tokens=lambda text: 3,
                max_output_tokens=10,
                timeout_seconds=1,
                max_retries=1,
                retryable_codes=frozenset({"ai_unavailable"}),
            )

        # Fixture only; no production analysis route is introduced.
        self.app.add_api_route(
            "/v1/analyze/text", fixture_analysis, methods=["POST"]
        )

    def send(self, expected_code="rate_limited", expected_status=429):
        self.output.seek(0)
        self.output.truncate(0)
        trace_id = str(uuid4())
        with TestClient(self.app) as client:
            response = client.post(
                "/v1/analyze/text",
                headers={"X-Request-Id": trace_id},
            )

        self.assertEqual(response.status_code, expected_status)
        payload = response.json()
        component_validator("Error").validate(payload)
        self.assertEqual(payload["code"], expected_code)
        self.assertEqual(payload["traceId"], trace_id)
        self.assertEqual(response.headers["X-Request-Id"], trace_id)

        records = [
            json.loads(line) for line in self.output.getvalue().splitlines()
        ]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["traceId"], trace_id)
        self.assertEqual(records[0]["errorCode"], expected_code)
        self.assertNotIn(self.private, response.text + self.output.getvalue())
        return response

    def test_valid_retry_after_reaches_429(self):
        for value, expected in (
            ("0030", "30"),
            ("Wed, 21 Oct 2015 07:28:00 GMT",
             "Wed, 21 Oct 2015 07:28:00 GMT"),
        ):
            with self.subTest(value=value):
                self.failure = ProviderRateLimited(value)
                response = self.send()
                self.assertEqual(response.headers["Retry-After"], expected)

        self.assertEqual(self.client_stub.complete.await_count, 2)

    def test_missing_retry_after_is_omitted(self):
        response = self.send()
        self.assertNotIn("Retry-After", response.headers)
        self.client_stub.complete.assert_awaited_once_with(
            text="fictional-cleaned", max_output_tokens=10
        )

    def test_invalid_retry_after_is_neither_returned_nor_logged(self):
        sentinel = "fictional-private-header-sentinel"
        self.failure = ProviderRateLimited(sentinel)
        response = self.send()
        self.assertNotIn("Retry-After", response.headers)
        self.assertNotIn(
            sentinel,
            response.text + str(dict(response.headers)) + self.output.getvalue(),
        )

    def test_retry_after_is_not_added_to_other_error_codes(self):
        self.failure = ServiceError("ai_unavailable")
        self.failure.retry_after = "30"
        response = self.send("ai_unavailable", 503)
        self.assertNotIn("Retry-After", response.headers)
        self.client_stub.complete.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
