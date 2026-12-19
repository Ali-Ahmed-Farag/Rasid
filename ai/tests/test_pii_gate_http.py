"""Verify PII gate failures through the existing HTTP error handlers."""

import io
import json
import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

from fastapi.testclient import TestClient

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.logging_policy import RequestMetadataFormatter
from rasid_ai.pii_gate import scrub_text
from test_contract import component_validator


class PiiGateHttpTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        config = Path(directory.name) / "embeddings.json"
        config.write_text(
            json.dumps({"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional-test-model", "vectorSize": 3}),
            encoding="utf-8",
        )

        self.output = io.StringIO()
        logger = logging.Logger("pii-gate-http-test", logging.INFO)
        logger.propagate = False
        handler = logging.StreamHandler(self.output)
        handler.setFormatter(RequestMetadataFormatter("test-version"))
        logger.addHandler(handler)
        self.addCleanup(handler.close)

        self.scrubber = None
        self.downstream = Mock()
        self.sentinel = "fictional-private-content-sentinel"

        self.app = create_app(
            config,
            lambda settings: RuntimeState(3),
            version="test-version",
            request_logger=logger,
        )

        async def fictional_analysis():
            cleaned = scrub_text(self.sentinel, self.scrubber)
            self.downstream(cleaned)
            return {"fixture": True}

        # Test fixture only; production analysis routes remain unimplemented.
        self.app.add_api_route(
            "/v1/analyze/text", fictional_analysis, methods=["POST"]
        )

    def assert_safe_failure(self):
        trace_id = str(uuid4())
        with TestClient(self.app) as client:
            response = client.post(
                "/v1/analyze/text",
                headers={"X-Request-Id": trace_id},
            )

        self.assertEqual(response.status_code, 422)
        payload = response.json()
        component_validator("Error").validate(payload)
        self.assertEqual(payload["code"], "pii_scrub_failed")
        self.assertEqual(payload["traceId"], trace_id)
        self.assertEqual(response.headers["X-Request-Id"], trace_id)
        self.downstream.assert_not_called()

        records = [
            json.loads(line) for line in self.output.getvalue().splitlines()
        ]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["traceId"], trace_id)
        self.assertEqual(records[0]["errorCode"], "pii_scrub_failed")
        self.assertNotIn(
            self.sentinel, response.text + self.output.getvalue()
        )

    def test_missing_scrubber_returns_safe_422(self):
        self.assert_safe_failure()

    def test_scrubber_exception_returns_safe_422(self):
        self.scrubber = Mock(side_effect=RuntimeError(self.sentinel))
        self.assert_safe_failure()
        self.scrubber.assert_called_once_with(self.sentinel)

    def test_invalid_scrubber_output_returns_safe_422(self):
        self.scrubber = Mock(return_value=None)
        self.assert_safe_failure()


if __name__ == "__main__":
    unittest.main(verbosity=2)
