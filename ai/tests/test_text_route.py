"""Verify authenticated text HTTP requests and safe error responses."""

import os
import unittest
from unittest.mock import AsyncMock, patch
from uuid import UUID

from fastapi.testclient import TestClient

from rasid_ai.errors import ServiceError
from rasid_ai.runtime import create_runtime_app


ROUTE = "/v1/analyze/text"
HEADERS = {"X-Service-Key": "synthetic-test-key"}


class TextRouteTests(unittest.TestCase):

    def make_app(self, executor=None):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": "offline-integration",
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
        }, clear=True):
            return create_runtime_app(text_executor=executor)

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status)
        payload = response.json()
        self.assertEqual(payload["code"], code)
        self.assertEqual(
            set(payload), {"code", "message", "traceId"}
        )
        UUID(payload["traceId"])
        self.assertEqual(
            payload["traceId"],
            response.headers["X-Request-Id"],
        )

    def test_missing_service_key(self):
        executor = AsyncMock()
        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE, json={"content": "Synthetic text"}
            )

        self.assert_error(response, 401, "unauthorized")
        executor.assert_not_awaited()

    def test_incorrect_service_key(self):
        executor = AsyncMock()
        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                json={"content": "Synthetic text"},
                headers={"X-Service-Key": "incorrect"},
            )

        self.assert_error(response, 401, "unauthorized")
        executor.assert_not_awaited()

    def test_authentication_precedes_body_validation(self):
        with TestClient(self.make_app()) as client:
            response = client.post(
                ROUTE,
                content=b"invalid-json",
                headers={"Content-Type": "application/json"},
            )

        self.assert_error(response, 401, "unauthorized")

    def test_invalid_json(self):
        executor = AsyncMock()
        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                content=b"{",
                headers={
                    **HEADERS,
                    "Content-Type": "application/json",
                },
            )

        self.assert_error(response, 400, "validation_error")
        executor.assert_not_awaited()

    def test_invalid_text_inputs(self):
        executor = AsyncMock()
        with TestClient(self.make_app(executor)) as client:
            for payload in (
                {},
                {"content": ""},
                {"content": "   "},
                {"content": 123},
                {"content": "a" * 4001},
            ):
                with self.subTest(payload=payload):
                    response = client.post(
                        ROUTE, json=payload, headers=HEADERS
                    )
                    self.assert_error(
                        response, 400, "validation_error"
                    )

        executor.assert_not_awaited()

    def test_oversized_body(self):
        with TestClient(self.make_app()) as client:
            response = client.post(
                ROUTE,
                content=b"x" * 65537,
                headers={
                    **HEADERS,
                    "Content-Type": "application/json",
                },
            )

        self.assert_error(response, 400, "validation_error")

    def test_unconfigured_executor(self):
        with TestClient(self.make_app()) as client:
            response = client.post(
                ROUTE,
                json={"content": "Hello مرحبا"},
                headers=HEADERS,
            )

        self.assert_error(response, 503, "ai_unavailable")

    def test_privacy_failure(self):
        executor = AsyncMock(
            side_effect=ServiceError("pii_scrub_failed")
        )
        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                json={"content": "Synthetic private content"},
                headers=HEADERS,
            )

        self.assert_error(response, 422, "pii_scrub_failed")
        self.assertNotIn(
            "Synthetic private content", response.text
        )

    def test_analysis_timeout(self):
        executor = AsyncMock(
            side_effect=ServiceError("ai_timeout")
        )
        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                json={"content": "Synthetic text"},
                headers=HEADERS,
            )

        self.assert_error(response, 504, "ai_timeout")

    def test_invalid_executor_response(self):
        executor = AsyncMock(return_value={})
        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                json={"content": "Synthetic text"},
                headers=HEADERS,
            )

        self.assert_error(response, 500, "internal_error")

    def test_successful_multilingual_requests(self):
        import json
        from pathlib import Path

        fixture = (
            Path(__file__).resolve().parents[1]
            / "stub-responses/unsure.json"
        )
        expected = json.loads(fixture.read_text(encoding="utf-8"))
        executor = AsyncMock(return_value=expected)

        with TestClient(self.make_app(executor)) as client:
            for content in (
                "Synthetic English text",
                "رسالة عربية تجريبية",
                "Synthetic رسالة تجريبية",
            ):
                with self.subTest(content=content):
                    response = client.post(
                        ROUTE,
                        json={"content": content},
                        headers=HEADERS,
                    )
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json(), expected)
                    executor.assert_awaited_with(content)
                    UUID(response.headers["X-Request-Id"])

    def test_actual_pipeline_integration(self):
        import json
        from functools import partial
        from pathlib import Path

        from rasid_ai.fact_researcher import FactResearchResult
        from rasid_ai.link_checker import LinkAnalysis
        from rasid_ai.message_analyzer import MessageAnalysis
        from rasid_ai.response_contract import ResponseContract
        from rasid_ai.text_executor import execute_text_analysis
        from rasid_ai.writer_assembly import WriterAssembly

        root = Path(__file__).resolve().parents[1]
        contract = ResponseContract(root / "openapi.yaml")
        fixture = json.loads(
            (root / "stub-responses/unsure.json").read_text(
                encoding="utf-8"
            )
        )

        extracted = {
            "claims": [],
            "links": [],
            "phones": [],
            "entities": [],
        }

        message = AsyncMock(return_value=MessageAnalysis(
            "Succeeded", extracted
        ))
        links = AsyncMock(return_value=LinkAnalysis(
            "Skipped", [], []
        ))
        research = AsyncMock(return_value=FactResearchResult(
            "Skipped", [], []
        ))

        async def writer(content, *, agents, **kwargs):
            return WriterAssembly({
                **fixture,
                "extracted": extracted,
                "agents": dict(agents),
            }, ())

        executor = partial(
            execute_text_analysis,
            contract=contract,
            message_agent=message,
            link_agent=links,
            research_agent=research,
            writer_agent=writer,
            token_limit=6000,
        )

        content = "Synthetic text رسالة تجريبية"

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                json={"content": content},
                headers=HEADERS,
            )

        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result["verdict"], "Unsure")
        self.assertIsNone(result["category"])
        self.assertEqual(result["agents"], {
            "messageAnalyzer": "Succeeded",
            "linkChecker": "Skipped",
            "factResearcher": "Skipped",
            "verdictWriter": "Succeeded",
        })

        contract.validate(result, input_type="text")
        message.assert_awaited_once()
        links.assert_awaited_once()
        research.assert_awaited_once()
        self.assertEqual(message.await_args.args, (content,))

    def test_request_reading_timeout(self):
        import asyncio

        async def slow_reader(request):
            await asyncio.sleep(1)

        executor = AsyncMock()

        with (
            patch(
                "rasid_ai.text_route.JSON_READ_TIMEOUT_SECONDS",
                0.01,
            ),
            patch(
                "rasid_ai.text_route.read_json_request",
                side_effect=slow_reader,
            ),
            TestClient(self.make_app(executor)) as client,
        ):
            response = client.post(
                ROUTE,
                json={"content": "Synthetic text"},
                headers=HEADERS,
            )

        self.assert_error(response, 504, "ai_timeout")
        executor.assert_not_awaited()

    def test_duplicate_service_keys(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                json={"content": "Synthetic text"},
                headers=[
                    ("X-Service-Key", "synthetic-test-key"),
                    ("X-Service-Key", "synthetic-test-key"),
                ],
            )

        self.assert_error(response, 401, "unauthorized")
        executor.assert_not_awaited()

    def test_error_preserves_request_id(self):
        trace_id = "12345678-1234-4234-8234-123456789abc"

        with TestClient(self.make_app()) as client:
            response = client.post(
                ROUTE,
                json={"content": "Synthetic text"},
                headers={
                    **HEADERS,
                    "X-Request-Id": trace_id,
                },
            )

        self.assert_error(response, 503, "ai_unavailable")
        self.assertEqual(response.json()["traceId"], trace_id)
        self.assertEqual(
            response.headers["X-Request-Id"], trace_id
        )

    def test_unauthorized_request_does_not_read_body(self):
        executor = AsyncMock()

        with (
            patch(
                "rasid_ai.text_route.read_json_request",
                new_callable=AsyncMock,
            ) as reader,
            TestClient(self.make_app(executor)) as client,
        ):
            response = client.post(
                ROUTE,
                json={"content": "Synthetic private text"},
            )

        self.assert_error(response, 401, "unauthorized")
        reader.assert_not_awaited()
        executor.assert_not_awaited()

    def test_request_logs_exclude_sensitive_content(self):
        import io
        import json
        from contextlib import redirect_stdout

        secret = "synthetic-private-service-key"
        content = "PRIVATE_TEST_CONTENT_12345"
        output = io.StringIO()

        with redirect_stdout(output):
            with patch.dict(os.environ, {
                "RASID_AI_RUNTIME_MODE": "offline-integration",
                "RASID_AI_SERVICE_KEY": secret,
            }, clear=True):
                app = create_runtime_app()

            with TestClient(app) as client:
                response = client.post(
                    ROUTE,
                    json={"content": content},
                    headers={"X-Service-Key": secret},
                )

        self.assert_error(response, 503, "ai_unavailable")

        logs = output.getvalue()

        self.assertNotIn(secret, logs)
        self.assertNotIn(content, logs)
        self.assertNotIn(secret, response.text)
        self.assertNotIn(content, response.text)

        records = [
            json.loads(line)
            for line in logs.splitlines()
            if line.strip()
        ]

        self.assertEqual(len(records), 1)
        record = records[0]

        self.assertEqual(record["endpoint"], ROUTE)
        self.assertEqual(record["errorCode"], "ai_unavailable")
        self.assertEqual(
            record["traceId"],
            response.headers["X-Request-Id"],
        )
        self.assertGreaterEqual(record["latencyMs"], 0)
