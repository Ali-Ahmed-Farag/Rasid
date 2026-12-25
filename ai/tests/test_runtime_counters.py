"""Verify content-free counters and multilingual runtime logging."""

import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from rasid_ai.runtime import create_offline_runtime_app


class RuntimeCountersTests(unittest.TestCase):

    def make_app(self, mode="offline-integration"):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": mode,
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
        }):
            return create_offline_runtime_app()

    def test_multilingual_requests_and_private_logs(self):
        samples = [
            "Synthetic private English message",
            "رسالة عربية تجريبية خاصة",
            "رسالة Mixed تجريبية خاصة",
        ]

        for mode in (
            "offline-integration",
            "offline-bilingual-draft",
        ):
            with self.subTest(mode=mode):
                output = io.StringIO()
                trace_ids = []

                with redirect_stdout(output):
                    app = self.make_app(mode)

                    with TestClient(app) as client:
                        for content in samples:
                            trace_id = str(uuid4())
                            trace_ids.append(trace_id)

                            response = client.post(
                                "/v1/analyze/text",
                                json={"content": content},
                                headers={
                                    "X-Service-Key": "synthetic-test-key",
                                    "X-Request-Id": trace_id,
                                },
                            )

                            self.assertEqual(response.status_code, 200)
                            self.assertEqual(
                                response.headers["X-Request-Id"],
                                trace_id,
                            )

                snapshot = app.state.request_counters.snapshot()
                self.assertEqual(
                    snapshot["/v1/analyze/text"]["request_count"], 3
                )

                logs = output.getvalue()

                for content in samples:
                    self.assertNotIn(content, logs)
                    self.assertNotIn(content, repr(snapshot))

                self.assertNotIn("synthetic-test-key", logs)

                records = [
                    json.loads(line)
                    for line in logs.splitlines()
                ]

                self.assertEqual(
                    {record["traceId"] for record in records},
                    set(trace_ids),
                )

    def test_health_requests_are_counted(self):
        app = self.make_app()

        with TestClient(app) as client:
            for _ in range(3):
                self.assertEqual(
                    client.get("/v1/health").status_code, 200
                )

        values = app.state.request_counters.snapshot()
        self.assertEqual(
            values["/v1/health"]["request_count"], 3
        )
        self.assertGreaterEqual(
            values["/v1/health"]["latency_ms_total"], 0
        )

    def test_failed_requests_are_counted(self):
        app = self.make_app()

        with TestClient(app) as client:
            response = client.post(
                "/v1/analyze/text",
                json={"content": "synthetic-private-content"},
            )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            app.state.request_counters.snapshot()
            ["/v1/analyze/text"]["request_count"], 1
        )

    def test_unknown_paths_are_excluded(self):
        app = self.make_app()

        with TestClient(app) as client:
            client.get("/synthetic-private-path")

        values = app.state.request_counters.snapshot()

        self.assertNotIn("/synthetic-private-path", values)
        self.assertEqual(
            sum(v["request_count"] for v in values.values()), 0
        )

    def test_application_instances_are_independent(self):
        first = self.make_app()
        second = self.make_app()

        with TestClient(first) as client:
            client.get("/v1/health")

        self.assertEqual(
            second.state.request_counters.snapshot()
            ["/v1/health"]["request_count"], 0
        )
