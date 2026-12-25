"""Verify aggregate instrumentation without external processing."""

import asyncio
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from rasid_ai.component_context import (
    bind_component_counters,
    current_component_counters,
)
from rasid_ai.component_counters import ComponentCounters
from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import (
    ProviderReply,
    ProviderUnavailable,
    generate_text,
)
from rasid_ai.llm_retries import generate_with_retries
from rasid_ai.orchestrator import AGENT_ORDER, run_agent_pipeline
from rasid_ai.runtime import create_offline_runtime_app
from rasid_ai.token_budget import (
    ScanTokenBudget,
    TokenBudgetExceeded,
)


class InstrumentationTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.counters = ComponentCounters()
        self.client = AsyncMock()
        self.client.complete.return_value = ProviderReply(
            "Synthetic reply", 3, 2
        )

    async def generate(self, **overrides):
        options = {
            "scrubber": lambda text: "[EMAIL]",
            "client": self.client,
            "budget": ScanTokenBudget(100),
            "count_input_tokens": lambda text: 3,
            "max_output_tokens": 10,
            "timeout_seconds": 1,
        }
        options.update(overrides)

        with bind_component_counters(self.counters):
            return await generate_text(
                "رسالة Synthetic private input",
                **options,
            )

    async def test_provider_success(self):
        await self.generate()
        values = self.counters.snapshot()["provider"]

        self.assertEqual(values["attempts"], 1)
        self.assertEqual(values["succeeded"], 1)
        self.assertEqual(values["failed"], 0)

    async def test_privacy_failure_has_no_provider_attempt(self):
        with self.assertRaises(ServiceError) as caught:
            await self.generate(scrubber=None)

        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.client.complete.assert_not_called()
        self.assertEqual(
            self.counters.snapshot()["provider"]["attempts"], 0
        )

    async def test_budget_failure_has_no_provider_attempt(self):
        with self.assertRaises(TokenBudgetExceeded):
            await self.generate(budget=ScanTokenBudget(12))

        self.client.complete.assert_not_called()
        self.assertEqual(
            self.counters.snapshot()["provider"]["attempts"], 0
        )

    async def test_provider_failure(self):
        self.client.complete.side_effect = ProviderUnavailable()

        with self.assertRaises(ServiceError):
            await self.generate()

        values = self.counters.snapshot()["provider"]
        self.assertEqual(values["attempts"], 1)
        self.assertEqual(values["failed"], 1)

    async def test_invalid_reply_is_failed(self):
        self.client.complete.return_value = ProviderReply("", 3, 2)

        with self.assertRaises(ServiceError):
            await self.generate()

        self.assertEqual(
            self.counters.snapshot()["provider"]["failed"], 1
        )

    async def test_provider_timeout(self):
        async def blocked(**kwargs):
            await asyncio.Event().wait()

        self.client.complete.side_effect = blocked

        with self.assertRaises(ServiceError) as caught:
            await self.generate(timeout_seconds=0.02)

        self.assertEqual(caught.exception.code, "ai_timeout")
        self.assertEqual(
            self.counters.snapshot()["provider"]["failed"], 1
        )

    async def test_cancellation_is_preserved(self):
        self.client.complete.side_effect = asyncio.CancelledError()

        with self.assertRaises(asyncio.CancelledError):
            await self.generate()

        self.assertEqual(
            self.counters.snapshot()["provider"]["failed"], 1
        )
        self.assertIsNone(current_component_counters())

    async def test_retry_counts_separate_attempts(self):
        self.client.complete.side_effect = [
            ProviderUnavailable(),
            ProviderReply("Synthetic reply", 3, 2),
        ]

        with bind_component_counters(self.counters):
            await generate_with_retries(
                "Synthetic input",
                scrubber=lambda text: "[EMAIL]",
                client=self.client,
                budget=ScanTokenBudget(100),
                count_input_tokens=lambda text: 3,
                max_output_tokens=10,
                timeout_seconds=1,
                max_retries=1,
                retryable_codes=frozenset({"ai_unavailable"}),
            )

        values = self.counters.snapshot()["provider"]
        self.assertEqual(values["attempts"], 2)
        self.assertEqual(values["succeeded"], 1)
        self.assertEqual(values["failed"], 1)

    async def test_agent_final_outcomes(self):
        operations = dict.fromkeys(AGENT_ORDER)

        operations["messageAnalyzer"] = AsyncMock(
            return_value=SimpleNamespace(status="Succeeded")
        )
        operations["linkChecker"] = AsyncMock(
            side_effect=RuntimeError("Private synthetic sentinel")
        )

        with bind_component_counters(self.counters):
            result = await run_agent_pipeline(
                operations,
                budget=ScanTokenBudget(100),
                timeout_seconds=1,
            )

        snapshot = self.counters.snapshot()

        for name, status in result.agents.items():
            self.assertEqual(snapshot["agents"][name][status], 1)

        self.assertNotIn(
            "Private synthetic sentinel", repr(snapshot)
        )

    async def test_fatal_agent_failure_stops_pipeline(self):
        operations = dict.fromkeys(AGENT_ORDER)

        operations["messageAnalyzer"] = AsyncMock(
            side_effect=ServiceError("pii_scrub_failed")
        )

        with bind_component_counters(self.counters):
            with self.assertRaises(ServiceError):
                await run_agent_pipeline(
                    operations,
                    budget=ScanTokenBudget(100),
                    timeout_seconds=1,
                )

        agents = self.counters.snapshot()["agents"]
        self.assertEqual(agents["messageAnalyzer"]["Failed"], 1)
        self.assertEqual(agents["verdictWriter"]["Skipped"], 0)

    async def test_concurrent_context_isolation(self):
        first = ComponentCounters()
        second = ComponentCounters()

        async def worker(counters, count):
            with bind_component_counters(counters):
                for _ in range(count):
                    await asyncio.sleep(0)
                    current_component_counters().record_provider(
                        True, 1
                    )

        await asyncio.gather(
            worker(first, 3),
            worker(second, 5),
        )

        self.assertEqual(first.snapshot()["provider"]["attempts"], 3)
        self.assertEqual(second.snapshot()["provider"]["attempts"], 5)
        self.assertIsNone(current_component_counters())


class RuntimeInstrumentationTests(unittest.TestCase):

    def make_app(self, mode):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": mode,
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
            "RASID_PII_PATTERNS_PATH": "",
        }):
            return create_offline_runtime_app()

    def test_multilingual_runtime_agent_counters(self):
        samples = (
            "Synthetic English message",
            "رسالة عربية تجريبية",
            "رسالة Mixed تجريبية",
        )

        for mode in (
            "offline-integration",
            "offline-bilingual-draft",
        ):
            with self.subTest(mode=mode):
                app = self.make_app(mode)
                other = self.make_app(mode)

                with TestClient(app) as client:
                    for sample in samples:
                        response = client.post(
                            "/v1/analyze/text",
                            json={"content": sample},
                            headers={
                                "X-Service-Key": "synthetic-test-key"
                            },
                        )
                        self.assertEqual(response.status_code, 200)

                snapshot = app.state.component_counters.snapshot()

                for values in snapshot["agents"].values():
                    self.assertEqual(
                        sum(values[key] for key in (
                            "Succeeded", "Failed", "Skipped"
                        )),
                        3,
                    )

                self.assertEqual(
                    snapshot["provider"]["attempts"], 0
                )

                for sample in samples:
                    self.assertNotIn(sample, repr(snapshot))

                for values in (
                    other.state.component_counters.snapshot()
                    ["agents"].values()
                ):
                    self.assertEqual(
                        sum(values[key] for key in (
                            "Succeeded", "Failed", "Skipped"
                        )),
                        0,
                    )
