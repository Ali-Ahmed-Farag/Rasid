"""Test default tracing and malformed-header failure paths."""

import contextlib
import io
import json
import logging
import tempfile
import unittest
from pathlib import Path
from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.logging_policy import RequestMetadataFormatter
from rasid_ai.request_context import REQUEST_TRACE_ID
from test_contract import CONTRACT, validator_for



def health_error_validator(status):
    response = CONTRACT["paths"]["/v1/health"]["get"]["responses"][str(status)]
    name = response["$ref"].rsplit("/", 1)[1]
    schema = CONTRACT["components"]["responses"][name]["content"]["application/json"]["schema"]
    return validator_for(schema)


class TraceRegressionTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "embeddings.json"
        self.path.write_text(
            json.dumps({"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional", "vectorSize": 3}),
            encoding="utf-8",
        )
        self.output = io.StringIO()
        self.logger = logging.Logger("trace-regression", logging.INFO)
        handler = logging.StreamHandler(self.output)
        handler.setFormatter(RequestMetadataFormatter("test-version"))
        self.logger.addHandler(handler)
        self.addCleanup(handler.close)

    def make_app(self, resolver=None):
        return create_app(
            self.path,
            lambda config: RuntimeState(3),
            version="test-version",
            request_logger=self.logger,
            trace_id_resolver=resolver,
        )

    def records(self):
        return [
            json.loads(line)
            for line in self.output.getvalue().splitlines()
        ]

    def test_default_factory_always_installs_tracing(self):
        captured = io.StringIO()
        trace_id = str(uuid4())
        with contextlib.redirect_stdout(captured):
            app = create_app(
                self.path,
                lambda config: RuntimeState(3),
                version="test-version",
            )
            with TestClient(app) as client:
                response = client.get(
                    "/v1/health", headers={"X-Request-Id": trace_id}
                )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["X-Request-Id"], trace_id)
        record = json.loads(captured.getvalue().splitlines()[0])
        self.assertEqual(record["traceId"], trace_id)

    def test_absent_ids_are_unique_and_context_is_reset(self):
        with TestClient(self.make_app()) as client:
            first = client.get("/v1/health")
            second = client.get("/v1/health")
        ids = [
            first.headers["X-Request-Id"],
            second.headers["X-Request-Id"],
        ]
        self.assertNotEqual(*ids)
        for value in ids:
            self.assertEqual(UUID(value).version, 4)
        self.assertEqual([record["traceId"] for record in self.records()], ids)
        self.assertIsNone(REQUEST_TRACE_ID.get())

    def test_invalid_headers_return_400_and_are_logged_safely(self):
        with TestClient(self.make_app()) as client:
            for value in ("", "not-a-guid", "fictional-invalid-sentinel"):
                response = client.get(
                    "/v1/health", headers={"X-Request-Id": value}
                )
                self.assertEqual(response.status_code, 400)
                payload = response.json()
                self.assertEqual(payload["code"], "validation_error")
                health_error_validator(400).validate(payload)
                self.assertEqual(
                    payload["traceId"], response.headers["X-Request-Id"]
                )
                UUID(payload["traceId"])
                self.assertNotIn("sentinel", response.text)

        records = self.records()
        self.assertEqual(len(records), 3)
        for record in records:
            self.assertEqual(record["errorCode"], "validation_error")
            UUID(record["traceId"])
        self.assertNotIn("sentinel", self.output.getvalue())

    def test_duplicate_headers_are_rejected_without_selecting_one(self):
        first, second = str(uuid4()), str(uuid4())
        with TestClient(self.make_app()) as client:
            response = client.get(
                "/v1/health",
                headers=[
                    ("X-Request-Id", first),
                    ("X-Request-Id", second),
                ],
            )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "validation_error")
        self.assertNotIn(response.headers["X-Request-Id"], (first, second))
        self.assertEqual(len(self.records()), 1)

    def test_inner_logs_receive_request_context(self):
        app = self.make_app()

        async def fixture():
            self.logger.warning("fictional-inner-message-sentinel")
            return {"testOnly": True}

        app.add_api_route("/v1/analyze/text", fixture, methods=["POST"])
        trace_id = str(uuid4())
        with TestClient(app) as client:
            response = client.post(
                "/v1/analyze/text", headers={"X-Request-Id": trace_id}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.records()), 2)
        self.assertTrue(
            all(record["traceId"] == trace_id for record in self.records())
        )
        self.assertNotIn("sentinel", self.output.getvalue())

    def test_unexpected_exception_keeps_safe_correlation_after_unwind(self):
        app = self.make_app()
        error = RuntimeError("fictional-private-error-sentinel")

        async def fixture():
            raise error

        app.add_api_route("/v1/analyze/text", fixture, methods=["POST"])
        trace_id = str(uuid4())
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.post(
                "/v1/analyze/text", headers={"X-Request-Id": trace_id}
            )
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["traceId"], trace_id)
        self.assertEqual(self.records()[0]["errorCode"], "internal_error")

        server_record = logging.LogRecord(
            "uvicorn.error", logging.ERROR, "", 0,
            "fictional-server-message-sentinel", (), None,
        )
        server_record.exc_info = (type(error), error, error.__traceback__)
        formatted = RequestMetadataFormatter("test-version").format(server_record)
        payload = json.loads(formatted)
        self.assertEqual(payload["traceId"], trace_id)
        self.assertEqual(payload["errorCode"], "internal_error")
        self.assertNotIn("sentinel", formatted)
        self.assertIsNone(REQUEST_TRACE_ID.get())

    def test_unexpected_resolver_failure_still_has_trace_and_log(self):
        def broken_resolver(value):
            raise RuntimeError("fictional-resolver-sentinel")

        with TestClient(
            self.make_app(broken_resolver),
            raise_server_exceptions=False,
        ) as client:
            response = client.get("/v1/health")

        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json()["code"], "internal_error")
        health_error_validator(500).validate(response.json())
        self.assertEqual(
            response.json()["traceId"], response.headers["X-Request-Id"]
        )
        self.assertEqual(len(self.records()), 1)
        self.assertEqual(
            self.records()[0]["traceId"],
            response.headers["X-Request-Id"],
        )
        self.assertNotIn(
            "sentinel", response.text + self.output.getvalue()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
