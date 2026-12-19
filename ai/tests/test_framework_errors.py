"""Exercise actual framework validation with fictional request inputs."""

import io
import json
import logging
import tempfile
import unittest
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.logging_policy import RequestMetadataFormatter


class FixtureTextInput(BaseModel):
    content: str


class FrameworkErrorTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        path = Path(self.directory.name) / "embeddings.json"
        path.write_text(
            json.dumps({"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional", "vectorSize": 3}),
            encoding="utf-8",
        )
        self.output = io.StringIO()
        logger = logging.Logger("framework-error-test", logging.INFO)
        handler = logging.StreamHandler(self.output)
        handler.setFormatter(RequestMetadataFormatter("test-version"))
        logger.addHandler(handler)
        self.addCleanup(handler.close)

        self.app = create_app(
            path,
            lambda config: RuntimeState(3),
            version="test-version",
            request_logger=logger,
            # Test-only policy for valid and absent IDs.
            trace_id_resolver=lambda value: UUID(value) if value else uuid4(),
        )
        self.http_status = 401

        async def typed_fixture(payload: FixtureTextInput):
            return {"testOnly": True}

        async def http_failure_fixture():
            raise HTTPException(
                status_code=self.http_status,
                detail="fictional-framework-detail-sentinel",
                headers={"X-Private": "fictional-header-sentinel"},
            )

        self.app.add_api_route(
            "/v1/analyze/text", typed_fixture, methods=["POST"]
        )
        self.app.add_api_route(
            "/v1/analyze/link", http_failure_fixture, methods=["POST"]
        )

    def assert_safe_error(self, response, status, code, trace_id):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.json()["code"], code)
        self.assertEqual(response.json()["traceId"], trace_id)
        self.assertEqual(response.headers["X-Request-Id"], trace_id)
        self.assertNotIn("sentinel", response.text)
        self.assertNotIn("sentinel", self.output.getvalue())
        self.assertNotIn("X-Private", response.headers)

    def test_wrong_type_returns_safe_400(self):
        trace_id = str(uuid4())
        with TestClient(self.app) as client:
            response = client.post(
                "/v1/analyze/text",
                json={"content": {"private": "fictional-body-sentinel"}},
                headers={"X-Request-Id": trace_id},
            )
        self.assert_safe_error(response, 400, "validation_error", trace_id)

    def test_missing_field_returns_safe_400(self):
        trace_id = str(uuid4())
        with TestClient(self.app) as client:
            response = client.post(
                "/v1/analyze/text",
                json={},
                headers={"X-Request-Id": trace_id},
            )
        self.assert_safe_error(response, 400, "validation_error", trace_id)

    def test_malformed_json_returns_safe_400(self):
        trace_id = str(uuid4())
        with TestClient(self.app) as client:
            response = client.post(
                "/v1/analyze/text",
                content='{"content": "fictional-json-sentinel"',
                headers={
                    "Content-Type": "application/json",
                    "X-Request-Id": trace_id,
                },
            )
        self.assert_safe_error(response, 400, "validation_error", trace_id)

    def test_framework_status_mappings(self):
        expected = {
            400: "validation_error",
            401: "unauthorized",
            413: "file_too_large",
            415: "unsupported_media_type",
            429: "rate_limited",
            500: "internal_error",
            503: "ai_unavailable",
            504: "ai_timeout",
        }
        with TestClient(self.app) as client:
            for status, code in expected.items():
                with self.subTest(status=status):
                    self.http_status = status
                    trace_id = str(uuid4())
                    response = client.post(
                        "/v1/analyze/link",
                        headers={"X-Request-Id": trace_id},
                    )
                    self.assert_safe_error(response, status, code, trace_id)

    def test_unclassified_framework_422_is_not_misidentified(self):
        self.http_status = 422
        trace_id = str(uuid4())
        with TestClient(self.app) as client:
            response = client.post(
                "/v1/analyze/link",
                headers={"X-Request-Id": trace_id},
            )
        self.assert_safe_error(response, 500, "internal_error", trace_id)

    def test_routing_statuses_remain_generic(self):
        with TestClient(self.app) as client:
            missing = client.get("/fictional-path-sentinel")
            method = client.get("/v1/analyze/text")
            self.http_status = 404
            custom = client.post("/v1/analyze/link")

        self.assertEqual(missing.status_code, 404)
        self.assertEqual(method.status_code, 405)
        self.assertEqual(custom.status_code, 404)
        self.assertEqual(custom.json(), {"detail": "Not Found"})
        self.assertIn("POST", method.headers["Allow"])
        for response in (missing, method, custom):
            self.assertNotIn("sentinel", response.text)
            self.assertIn("X-Request-Id", response.headers)


if __name__ == "__main__":
    unittest.main(verbosity=2)
