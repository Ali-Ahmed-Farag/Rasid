"""Exercise request tracing with an explicit test-only header policy."""

import io
import json
import logging
import unittest
from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from rasid_ai.logging_policy import RequestMetadataFormatter
from rasid_ai.request_observability import RequestObservabilityMiddleware


class RequestObservabilityTests(unittest.TestCase):
    def setUp(self):
        self.output = io.StringIO()
        self.logger = logging.Logger("rasid-ai-test", level=logging.INFO)
        self.logger.propagate = False
        handler = logging.StreamHandler(self.output)
        handler.setFormatter(RequestMetadataFormatter("test-version"))
        self.logger.addHandler(handler)
        self.addCleanup(handler.close)

        self.app = FastAPI()

        @self.app.get("/v1/health")
        async def health(request: Request):
            return {"testTraceId": str(request.state.trace_id)}

        @self.app.post("/v1/analyze/text")
        async def fictional_analysis(request: Request):
            await request.body()
            return {"testOnly": True}

        # Test-only policy for valid and absent headers.
        # This does not decide production behavior for invalid headers.
        self.app.add_middleware(
            RequestObservabilityMiddleware,
            logger=self.logger,
            trace_id_resolver=lambda value: UUID(value) if value else uuid4(),
        )

    def records(self):
        return [
            json.loads(line)
            for line in self.output.getvalue().splitlines()
        ]

    def test_backend_guid_is_propagated_to_state_header_and_log(self):
        trace_id = "00000000-0000-4000-8000-000000000001"
        with TestClient(self.app) as client:
            response = client.get(
                "/v1/health", headers={"X-Request-Id": trace_id}
            )
        self.assertEqual(response.headers["X-Request-Id"], trace_id)
        self.assertEqual(response.json()["testTraceId"], trace_id)
        self.assertEqual(self.records()[0]["traceId"], trace_id)
        self.assertEqual(self.records()[0]["endpoint"], "/v1/health")

    def test_absent_header_gets_a_new_guid_per_request(self):
        with TestClient(self.app) as client:
            first = client.get("/v1/health")
            second = client.get("/v1/health")
        ids = [
            first.headers["X-Request-Id"],
            second.headers["X-Request-Id"],
        ]
        for trace_id in ids:
            self.assertEqual(UUID(trace_id).version, 4)
        self.assertNotEqual(*ids)
        self.assertEqual(
            [record["traceId"] for record in self.records()], ids
        )

    def test_request_body_query_and_credentials_are_not_logged(self):
        with TestClient(self.app) as client:
            response = client.post(
                "/v1/analyze/text?private=fictional-query-sentinel",
                json={"content": "fictional-body-sentinel"},
                headers={"X-Service-Key": "fictional-key-sentinel"},
            )
        self.assertEqual(response.status_code, 200)
        output = self.output.getvalue()
        for sentinel in (
            "fictional-query-sentinel",
            "fictional-body-sentinel",
            "fictional-key-sentinel",
        ):
            self.assertNotIn(sentinel, output)
        self.assertEqual(
            self.records()[0]["endpoint"], "/v1/analyze/text"
        )

    def test_unknown_path_is_not_logged(self):
        with TestClient(self.app) as client:
            response = client.get("/fictional-private-path-sentinel")
        self.assertEqual(response.status_code, 404)
        self.assertIn("X-Request-Id", response.headers)
        self.assertNotIn(
            "fictional-private-path-sentinel", self.output.getvalue()
        )
        self.assertNotIn("endpoint", self.records()[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
