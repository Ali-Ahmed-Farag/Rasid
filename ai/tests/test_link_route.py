"""Verify authenticated URL analysis over HTTP without network access."""

import json
import os
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import AsyncMock, patch
from uuid import UUID

from fastapi.testclient import TestClient

from rasid_ai.errors import ServiceError
from rasid_ai.link_checker import LinkAnalysis
from rasid_ai.link_executor import execute_link_analysis
from rasid_ai.response_contract import ResponseContract
from rasid_ai.runtime import create_runtime_app
from rasid_ai.writer_assembly import WriterAssembly


ROOT = Path(__file__).resolve().parents[1]
ROUTE = "/v1/analyze/link"
HEADERS = {"X-Service-Key": "synthetic-test-key"}
URL = "https://example.org/path"


class LinkRouteTests(unittest.TestCase):

    def make_app(self, executor=None):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": "offline-integration",
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
        }, clear=True):
            return create_runtime_app(link_executor=executor)

    def assert_error(self, response, status, code):
        self.assertEqual(response.status_code, status)
        payload = response.json()
        self.assertEqual(
            set(payload), {"code", "message", "traceId"}
        )
        self.assertEqual(payload["code"], code)
        UUID(payload["traceId"])
        self.assertEqual(
            response.headers["X-Request-Id"],
            payload["traceId"],
        )

    def test_missing_authentication(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            response = client.post(ROUTE, json={"url": URL})

        self.assert_error(response, 401, "unauthorized")
        executor.assert_not_awaited()

    def test_invalid_urls_never_reach_executor(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            for payload in (
                {},
                {"url": ""},
                {"url": 123},
                {"url": "ftp://example.org"},
                {"url": "https://user:secret@example.org"},
                {"url": "https://example.org/a b"},
            ):
                with self.subTest(payload=payload):
                    response = client.post(
                        ROUTE, json=payload, headers=HEADERS
                    )
                    self.assert_error(
                        response, 400, "validation_error"
                    )

        executor.assert_not_awaited()

    def test_unconfigured_executor(self):
        with TestClient(self.make_app()) as client:
            response = client.post(
                ROUTE, json={"url": URL}, headers=HEADERS
            )

        self.assert_error(response, 503, "ai_unavailable")

    def test_invalid_executor_response(self):
        executor = AsyncMock(return_value={})

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE, json={"url": URL}, headers=HEADERS
            )

        self.assert_error(response, 500, "internal_error")

    def test_executor_errors(self):
        for code, status in (
            ("pii_scrub_failed", 422),
            ("ai_timeout", 504),
            ("ai_unavailable", 503),
        ):
            with self.subTest(code=code):
                executor = AsyncMock(
                    side_effect=ServiceError(code)
                )

                with TestClient(self.make_app(executor)) as client:
                    response = client.post(
                        ROUTE,
                        json={"url": URL},
                        headers=HEADERS,
                    )

                self.assert_error(response, status, code)
                self.assertNotIn(URL, response.text)

    def test_oversized_request(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                content=b"x" * 65537,
                headers={
                    **HEADERS,
                    "Content-Type": "application/json",
                },
            )

        self.assert_error(response, 400, "validation_error")
        executor.assert_not_awaited()

    def test_authentication_before_body_reading(self):
        executor = AsyncMock()

        with (
            patch(
                "rasid_ai.link_route.read_json_request",
                new_callable=AsyncMock,
            ) as reader,
            TestClient(self.make_app(executor)) as client,
        ):
            response = client.post(ROUTE, json={"url": URL})

        self.assert_error(response, 401, "unauthorized")
        reader.assert_not_awaited()
        executor.assert_not_awaited()

    def test_duplicate_json_keys(self):
        executor = AsyncMock()

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                content='{"url":"https://example.org","url":"https://example.com"}',
                headers={
                    **HEADERS,
                    "Content-Type": "application/json",
                },
            )

        self.assert_error(response, 400, "validation_error")
        executor.assert_not_awaited()

    def test_actual_pipeline_integration(self):
        contract = ResponseContract(ROOT / "openapi.yaml")

        fixture = json.loads(
            (ROOT / "stub-responses/unsure.json").read_text(
                encoding="utf-8"
            )
        )

        links = AsyncMock(
            return_value=LinkAnalysis("Succeeded", [], [])
        )

        async def writer(**kwargs):
            return WriterAssembly({
                **fixture,
                "extracted": kwargs["extracted"],
                "agents": dict(kwargs["agents"]),
                "ocrText": None,
            }, ())

        executor = partial(
            execute_link_analysis,
            contract=contract,
            link_agent=links,
            writer_agent=writer,
            token_limit=6000,
        )

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE,
                json={
                    "url": "HTTPS://Example.ORG/path#fragment"
                },
                headers=HEADERS,
            )

        self.assertEqual(response.status_code, 200)
        result = response.json()

        self.assertEqual(result["verdict"], "Unsure")
        self.assertIsNone(result["category"])

        self.assertEqual(result["agents"], {
            "messageAnalyzer": "Skipped",
            "linkChecker": "Succeeded",
            "factResearcher": "Skipped",
            "verdictWriter": "Succeeded",
        })

        contract.validate(result, input_type="link")
        links.assert_awaited_once()
        self.assertEqual(
            links.await_args.kwargs["input_url"], URL
        )

    def test_pipeline_privacy_failure_stops_writer(self):
        contract = ResponseContract(ROOT / "openapi.yaml")
        links = AsyncMock(
            side_effect=ServiceError("pii_scrub_failed")
        )
        writer = AsyncMock()

        executor = partial(
            execute_link_analysis,
            contract=contract,
            link_agent=links,
            writer_agent=writer,
            token_limit=6000,
        )

        with TestClient(self.make_app(executor)) as client:
            response = client.post(
                ROUTE, json={"url": URL}, headers=HEADERS
            )

        self.assert_error(response, 422, "pii_scrub_failed")
        writer.assert_not_awaited()
