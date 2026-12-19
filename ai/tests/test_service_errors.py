"""Test controlled error envelopes without real analysis implementations."""

import io
import json
import logging
import tempfile
import unittest
from pathlib import Path
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.errors import ERRORS, ServiceError
from rasid_ai.logging_policy import RequestMetadataFormatter
from test_contract import CONTRACT, component_validator



# Established HTTP mappings, independent of the implementation dictionary.
EXPECTED_STATUSES = {
    "validation_error": 400,
    "unauthorized": 401,
    "file_too_large": 413,
    "unsupported_media_type": 415,
    "image_unsupported": 422,
    "pii_scrub_failed": 422,
    "rate_limited": 429,
    "internal_error": 500,
    "ai_unavailable": 503,
    "ai_timeout": 504,
}

class ServiceErrorTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        config = Path(self.directory.name) / "embeddings.json"
        config.write_text(
            json.dumps({"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional-test-model", "vectorSize": 3}),
            encoding="utf-8",
        )
        self.output = io.StringIO()
        logger = logging.Logger("service-error-test", logging.INFO)
        logger.propagate = False
        handler = logging.StreamHandler(self.output)
        handler.setFormatter(RequestMetadataFormatter("test-version"))
        logger.addHandler(handler)
        self.addCleanup(handler.close)

        self.app = create_app(
            config,
            lambda settings: RuntimeState(3),
            version="test-version",
            request_logger=logger,
            # Test-only policy for valid and absent request IDs.
            trace_id_resolver=lambda value: UUID(value) if value else uuid4(),
        )
        self.error = ServiceError("internal_error")

        async def fictional_failure():
            raise self.error

        # Test fixture route only. No analysis implementation is added.
        self.app.add_api_route(
            "/v1/analyze/text", fictional_failure, methods=["POST"]
        )

    def test_all_ten_codes_have_correct_status_and_schema(self):
        check = component_validator("Error")
        self.assertEqual(
            set(ERRORS),
            set(CONTRACT["components"]["schemas"]["Error"]["properties"]["code"]["enum"]),
        )
        with TestClient(self.app) as client:
            for code, expected_status in EXPECTED_STATUSES.items():
                with self.subTest(code=code):
                    self.error = ServiceError(code)
                    trace_id = str(uuid4())
                    response = client.post(
                        "/v1/analyze/text",
                        headers={"X-Request-Id": trace_id},
                    )
                    self.assertEqual(response.status_code, expected_status)
                    check.validate(response.json())
                    self.assertEqual(response.json()["code"], code)
                    self.assertEqual(response.json()["traceId"], trace_id)
                    self.assertEqual(
                        response.headers["X-Request-Id"], trace_id
                    )

    def test_unexpected_exception_is_not_exposed(self):
        self.error = RuntimeError("fictional-private-exception-sentinel")
        trace_id = str(uuid4())
        with TestClient(self.app, raise_server_exceptions=False) as client:
            response = client.post(
                "/v1/analyze/text",
                headers={"X-Request-Id": trace_id},
            )
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["code"], "internal_error")
        self.assertEqual(response.json()["traceId"], trace_id)
        self.assertEqual(response.headers["X-Request-Id"], trace_id)
        self.assertNotIn(
            "fictional-private-exception-sentinel",
            response.text + self.output.getvalue(),
        )

    def test_generated_trace_matches_error_header_body_and_log(self):
        with TestClient(self.app) as client:
            response = client.post("/v1/analyze/text")
        trace_id = response.headers["X-Request-Id"]
        self.assertEqual(UUID(trace_id).version, 4)
        self.assertEqual(response.json()["traceId"], trace_id)
        record = json.loads(self.output.getvalue().splitlines()[0])
        self.assertEqual(record["traceId"], trace_id)


if __name__ == "__main__":
    unittest.main(verbosity=2)
