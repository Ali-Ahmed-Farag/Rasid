"""Exercise actual message/link agents through fixture HTTP routes only."""

import io
import json
import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from fastapi.testclient import TestClient

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.errors import InvalidModelOutput
from rasid_ai.fetch_http import FetchResponse
from rasid_ai.link_checker import check_links
from rasid_ai.llm_adapter import LlmClient, ProviderRateLimited, ProviderReply
from rasid_ai.logging_policy import RequestMetadataFormatter
from rasid_ai.message_analyzer import analyze_message
from rasid_ai.response_contract import ResponseContract
from rasid_ai.safe_fetcher import FetchPolicy
from rasid_ai.threat_feed import ThreatFeedClient
from rasid_ai.token_budget import ScanTokenBudget
from test_contract import AI_ROOT, component_validator


def policy():
    return FetchPolicy(
        allowed_ports=frozenset({80, 443}),
        allowed_media_types=frozenset({"text/plain"}),
        dns_timeout_seconds=1,
        connect_timeout_seconds=1,
        exchange_timeout_seconds=1,
        total_timeout_seconds=2,
        max_header_bytes=1024,
        max_body_bytes=64,
    )


class AgentServiceErrorHttpTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        config = Path(temp.name) / "embeddings.json"
        config.write_text(json.dumps({
            "modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional-model", "vectorSize": 3,
        }), encoding="utf-8")

        self.logs = io.StringIO()
        logger = logging.Logger("agent-error-fixture", logging.INFO)
        logger.propagate = False
        handler = logging.StreamHandler(self.logs)
        handler.setFormatter(RequestMetadataFormatter("test-version"))
        logger.addHandler(handler)
        self.addCleanup(handler.close)

        self.app = create_app(
            config, lambda settings: RuntimeState(3),
            version="test-version", request_logger=logger,
        )
        self.contract = ResponseContract(AI_ROOT / "openapi.yaml")
        self.llm = AsyncMock(spec=LlmClient)
        self.feed = AsyncMock(spec=ThreatFeedClient)
        self.fetch = AsyncMock(
            return_value=FetchResponse(200, (), b"fictional-body")
        )
        self.counter = Mock(return_value=3)
        self.agent = "message"
        self.failure = ProviderRateLimited()
        self.reply = None
        self.scrubber = lambda text: "Fictional claim."
        self.budget = ScanTokenBudget(100)

        async def fixture_analysis():
            if self.agent == "message":
                self.llm.complete.side_effect = self.failure
                self.llm.complete.return_value = self.reply
                return await analyze_message(
                    "FICTIONAL_PRIVATE_INPUT",
                    phone_extractor=lambda text: [],
                    scrubber=self.scrubber,
                    client=self.llm,
                    prompt="Fictional extraction instructions.",
                    budget=self.budget,
                    count_input_tokens=self.counter,
                    max_output_tokens=10,
                    timeout_seconds=1,
                    max_retries=1,
                    retryable_codes=frozenset({"ai_unavailable"}),
                )

            self.feed.lookup.side_effect = self.failure
            with patch("rasid_ai.link_checker.fetch_url", self.fetch):
                return await check_links(
                    input_url="https://example.org/path?fictional=value",
                    extracted_links=[],
                    feed_client=self.feed,
                    contract=self.contract,
                    fetch_policy=policy(),
                    timeout_seconds=2,
                    feed_timeout_seconds=1,
                    unsafe_link_status="Failed",
                )

        # Fixture routes instrument agents, not production endpoints.
        self.app.add_api_route(
            "/v1/analyze/text", fixture_analysis, methods=["POST"]
        )

    def send_error(self, status, code):
        self.logs.seek(0)
        self.logs.truncate(0)
        self.llm.reset_mock()
        self.feed.reset_mock()
        self.counter.reset_mock()
        self.budget = ScanTokenBudget(100)
        trace = str(uuid4())

        with TestClient(self.app) as client:
            response = client.post(
                "/v1/analyze/text", headers={"X-Request-Id": trace}
            )

        self.assertEqual(response.status_code, status)
        payload = response.json()
        component_validator("Error").validate(payload)
        self.assertEqual(payload["code"], code)
        self.assertEqual(payload["traceId"], trace)
        self.assertEqual(response.headers["X-Request-Id"], trace)

        records = [
            json.loads(line) for line in self.logs.getvalue().splitlines()
        ]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["traceId"], trace)
        self.assertEqual(records[0]["errorCode"], code)

        visible = (
            response.text + str(dict(response.headers))
            + self.logs.getvalue()
        )
        for value in (
            "FICTIONAL_PRIVATE_INPUT",
            "FICTIONAL_PRIVATE_OUTPUT",
            "FICTIONAL_PRIVATE_HEADER",
        ):
            self.assertNotIn(value, visible)
        return response

    def test_rate_limit_guidance_survives_both_agents_without_retry(self):
        for agent in ("message", "link"):
            for value, expected in (
                ("0012", "12"),
                (
                    "Wed, 21 Oct 2015 07:28:00 GMT",
                    "Wed, 21 Oct 2015 07:28:00 GMT",
                ),
                (None, None),
                ("FICTIONAL_PRIVATE_HEADER", None),
                ("12\r\nFICTIONAL_PRIVATE_HEADER", None),
            ):
                with self.subTest(agent=agent, header=value):
                    self.agent = agent
                    self.failure = ProviderRateLimited(value)
                    response = self.send_error(429, "rate_limited")
                    self.assertEqual(
                        response.headers.get("Retry-After"), expected
                    )
                    if agent == "message":
                        self.assertEqual(self.llm.complete.await_count, 1)
                        self.assertEqual(self.budget.charged, 13)
                        self.feed.lookup.assert_not_called()
                    else:
                        self.assertEqual(self.feed.lookup.await_count, 1)
                        self.llm.complete.assert_not_called()

    def test_invalid_model_json_is_http_500_without_retry(self):
        self.failure = None
        for raw in (
            "FICTIONAL_PRIVATE_OUTPUT",
            '{"claims":[],"claims":[],"links":[],"entities":[]}',
            '{"claims":NaN,"links":[],"entities":[]}',
            '{"claims":[],"links":[]}',
            '{"claims":["FICTIONAL_PRIVATE_OUTPUT"],"links":[],"entities":[]}',
        ):
            with self.subTest(raw=raw):
                self.reply = ProviderReply(raw, 3, 2)
                response = self.send_error(500, "internal_error")
                self.assertNotIn("Retry-After", response.headers)
                self.assertEqual(self.llm.complete.await_count, 1)
                self.assertEqual(self.budget.charged, 5)

    def test_malformed_provider_reply_is_http_500_without_retry(self):
        self.failure = None
        for reply in (
            object(),
            ProviderReply("", 3, 2),
            ProviderReply("FICTIONAL_PRIVATE_OUTPUT", True, 2),
            ProviderReply("FICTIONAL_PRIVATE_OUTPUT", 3, 11),
        ):
            with self.subTest(reply_type=type(reply).__name__):
                self.reply = reply
                self.send_error(500, "internal_error")
                self.assertEqual(self.llm.complete.await_count, 1)

    def test_scrub_failure_stops_http_processing_before_counting(self):
        self.scrubber = None
        self.send_error(422, "pii_scrub_failed")
        self.llm.complete.assert_not_called()
        self.counter.assert_not_called()
        self.assertEqual(self.budget.charged, 0)

    def test_invalid_output_type_keeps_only_established_public_code(self):
        error = InvalidModelOutput()
        self.assertEqual(str(error), "internal_error")
        self.assertEqual(error.args, ("internal_error",))
        self.assertEqual(error.__dict__, {"code": "internal_error"})


class OptionalFeedFailureTests(unittest.IsolatedAsyncioTestCase):
    async def test_malformed_optional_feed_response_remains_isolated(self):
        feed = AsyncMock(spec=ThreatFeedClient)
        feed.lookup.return_value = [{
            "type": "KnowledgeBase", "title": "Fictional", "url": None,
        }]
        fetch = AsyncMock(
            return_value=FetchResponse(200, (), b"fictional-body")
        )

        with patch("rasid_ai.link_checker.fetch_url", fetch):
            result = await check_links(
                input_url="https://example.org/path",
                extracted_links=[],
                feed_client=feed,
                contract=ResponseContract(AI_ROOT / "openapi.yaml"),
                fetch_policy=policy(),
                timeout_seconds=2,
                feed_timeout_seconds=1,
                unsafe_link_status="Failed",
            )

        self.assertEqual(result.status, "Failed")
        self.assertEqual(result.error_code, "internal_error")
        self.assertEqual(len(result.structural), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
