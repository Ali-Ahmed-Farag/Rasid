"""Verify interim Unicode privacy at external processing boundaries."""

import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.errors import ServiceError
from rasid_ai.fact_check import FactCheckClient
from rasid_ai.fact_check_lookup import lookup_fact_check
from rasid_ai.response_contract import ResponseContract
from rasid_ai.threat_feed import lookup_threat_sources
from rasid_ai.text_pipeline import run_text_pipeline
from rasid_ai.link_pipeline import run_link_pipeline
from rasid_ai.token_budget import ScanTokenBudget

from test_unicode_privacy import EXPECTED_CODES


ROOT = Path(__file__).resolve().parents[1]

SAMPLES = (
    "Contact synthetic@example.com",
    "تواصل عبر synthetic@example.com",
    "Rasid تواصل synthetic@example.com",
)


class ExternalUnicodeBoundaryTests(
    unittest.IsolatedAsyncioTestCase
):
    def setUp(self):
        self.contract = ResponseContract(ROOT / "openapi.yaml")

    async def test_fact_check_provider_is_not_called(self):
        client = AsyncMock(spec=FactCheckClient)
        scrubber = Mock(return_value="Clean claim")

        for sample in SAMPLES:
            for code in EXPECTED_CODES:
                text = sample[:4] + chr(code) + sample[4:]

                with self.assertRaises(ServiceError) as error:
                    await lookup_fact_check(
                        text,
                        scrubber=scrubber,
                        client=client,
                        timeout_seconds=1,
                        max_response_chars=100,
                    )

                self.assertEqual(
                    error.exception.code, "pii_scrub_failed"
                )

        client.lookup_claim.assert_not_called()
        scrubber.assert_not_called()

    async def test_threat_feed_provider_is_not_called(self):
        client = Mock()
        client.lookup = AsyncMock()

        for code in EXPECTED_CODES:
            for url in (
                "https://example.com/a" + chr(code) + "b",
                "https://example.com/?q=" + chr(code),
                "https://exam" + chr(code) + "ple.com",
            ):
                with self.assertRaises(ServiceError) as error:
                    await lookup_threat_sources(
                        url,
                        client=client,
                        contract=self.contract,
                        timeout_seconds=1,
                    )

                self.assertEqual(
                    error.exception.code, "pii_scrub_failed"
                )

        client.lookup.assert_not_called()

    async def test_text_pipeline_stops_before_all_agents(self):
        agents = [AsyncMock() for _ in range(4)]

        for sample in SAMPLES:
            for code in EXPECTED_CODES:
                budget = ScanTokenBudget(100)

                with self.assertRaises(ServiceError) as error:
                    await run_text_pipeline(
                        sample + chr(code),
                        contract=self.contract,
                        message_agent=agents[0],
                        link_agent=agents[1],
                        research_agent=agents[2],
                        writer_agent=agents[3],
                        budget=budget,
                        timeout_seconds=1,
                    )

                self.assertEqual(
                    error.exception.code, "pii_scrub_failed"
                )
                self.assertEqual(budget.charged, 0)

        for agent in agents:
            agent.assert_not_called()

    async def test_link_pipeline_stops_before_all_agents(self):
        link_agent = AsyncMock()
        writer_agent = AsyncMock()

        for code in EXPECTED_CODES:
            budget = ScanTokenBudget(100)

            with self.assertRaises(ServiceError) as error:
                await run_link_pipeline(
                    "https://example.com/a" + chr(code),
                    contract=self.contract,
                    link_agent=link_agent,
                    writer_agent=writer_agent,
                    budget=budget,
                    timeout_seconds=1,
                )

            self.assertEqual(
                error.exception.code, "pii_scrub_failed"
            )
            self.assertEqual(budget.charged, 0)

        link_agent.assert_not_called()
        writer_agent.assert_not_called()
