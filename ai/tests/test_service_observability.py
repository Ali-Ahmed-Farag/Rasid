"""Test observability integration with the service application factory."""

import io
import json
import logging
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.logging_policy import RequestMetadataFormatter
from rasid_ai.operational_counters import RequestCounters


class ServiceObservabilityTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.config_path = Path(self.directory.name) / "embeddings.json"
        self.config_path.write_text(
            json.dumps({"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional-test-model", "vectorSize": 3}),
            encoding="utf-8",
        )

        self.output = io.StringIO()
        self.logger = logging.Logger("service-observability-test", logging.INFO)
        self.logger.propagate = False
        handler = logging.StreamHandler(self.output)
        handler.setFormatter(RequestMetadataFormatter("test-version"))
        self.logger.addHandler(handler)
        self.addCleanup(handler.close)

        self.runtime = RuntimeState(3, True, True, True, True)
        self.counters = RequestCounters()
        self.app = create_app(
            self.config_path,
            lambda config: self.runtime,
            version="test-version",
            request_logger=self.logger,
            request_counters=self.counters,
            # Test-only valid/absent header policy.
            trace_id_resolver=lambda value: UUID(value) if value else uuid4(),
        )

    def records(self):
        return [
            json.loads(line)
            for line in self.output.getvalue().splitlines()
        ]

    def test_health_contract_and_trace_header(self):
        trace_id = str(uuid4())
        with TestClient(self.app) as client:
            response = client.get(
                "/v1/health", headers={"X-Request-Id": trace_id}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "status": "ok",
            "version": "test-version",
            "activeModel": "fictional-test-model",
        })
        self.assertEqual(response.headers["X-Request-Id"], trace_id)
        self.assertEqual(self.records()[0]["traceId"], trace_id)
        self.assertNotIn("fictional-test-model", self.output.getvalue())

    def test_degraded_health_keeps_trace(self):
        self.runtime.qdrant_available = False
        with TestClient(self.app) as client:
            response = client.get("/v1/health")
        self.assertEqual(response.json()["status"], "degraded")
        self.assertEqual(
            self.records()[0]["traceId"],
            response.headers["X-Request-Id"],
        )

    def test_concurrent_requests_keep_independent_ids(self):
        trace_ids = [str(uuid4()) for _ in range(12)]

        with TestClient(self.app) as client:
            def request(trace_id):
                response = client.get(
                    "/v1/health",
                    headers={"X-Request-Id": trace_id},
                )
                return response.status_code, response.headers["X-Request-Id"]

            with ThreadPoolExecutor(max_workers=4) as executor:
                responses = list(executor.map(request, trace_ids))

        self.assertEqual(responses, [(200, value) for value in trace_ids])
        records = self.records()
        self.assertEqual(len(records), len(trace_ids))
        self.assertEqual(
            self.counters.snapshot()["/v1/health"]["request_count"],
            len(trace_ids),
        )
        self.assertEqual(
            {record["traceId"] for record in records},
            set(trace_ids),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
