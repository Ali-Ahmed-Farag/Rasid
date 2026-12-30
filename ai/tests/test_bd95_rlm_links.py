"""Verify RLM boundaries without weakening direct URL protection."""

import json
from functools import partial
from rasid_ai.text_pipeline import run_text_pipeline
from rasid_ai.offline_adapters import offline_research, offline_writer
from rasid_ai.fetch_http import FetchResponse
from rasid_ai.threat_feed import ThreatFeedClient
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from rasid_ai.errors import ServiceError
from rasid_ai.link_checker import check_links
from rasid_ai.safe_fetcher import FetchPolicy
from rasid_ai.response_contract import ResponseContract
from types import SimpleNamespace
from rasid_ai.llm_adapter import LlmClient, ProviderReply
from rasid_ai.message_analyzer import analyze_message
from rasid_ai.message_links import extract_message_links
from rasid_ai.shared_pii import SharedPii
from rasid_ai.token_budget import ScanTokenBudget
from rasid_ai.unicode_privacy import reject_invisible_marks


RLM = chr(0x200F)
URL = "https://example.com/verify"

PREFIXES = (
    "تحقق من الرابط ",
    "بص على اللينك ده ",
    "راجع الرابط Verify ",
    "Check this link ",
)


class BD95RlmLinkTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.shared = SharedPii(
            Path("/de/contracts/pii/patterns.json")
        )

    async def test_adjacent_rlm_message_analysis(self):
        for prefix in PREFIXES:
            for before, after in (
                (RLM, ""),
                ("", RLM),
                (RLM, RLM),
                ("", RLM * 2),
            ):
                for suffix in ("", " متابعة"):
                    with self.subTest(
                        prefix=prefix,
                        before=bool(before),
                        after=len(after),
                        suffix=bool(suffix),
                    ):
                        raw = (
                            prefix + before + URL
                            + after + suffix
                        )

                        cleaned = self.shared.scrub(raw)

                        self.assertEqual(cleaned, raw)
                        self.assertEqual(
                            extract_message_links(cleaned),
                            [URL],
                        )

                        client = AsyncMock(spec=LlmClient)
                        client.complete.return_value = ProviderReply(
                            json.dumps({
                                "claims": [],
                                "links": [],
                                "entities": [],
                            }),
                            3, 2,
                        )

                        counter = Mock(return_value=3)

                        result = await analyze_message(
                            raw,
                            phone_extractor=lambda text: [],
                            scrubber=self.shared.scrub,
                            client=client,
                            prompt="Synthetic extraction instructions.",
                            budget=ScanTokenBudget(100),
                            count_input_tokens=counter,
                            max_output_tokens=10,
                            timeout_seconds=2,
                            max_retries=0,
                            retryable_codes=frozenset(),
                        )

                        self.assertEqual(
                            result.status, "Succeeded"
                        )
                        self.assertEqual(
                            result.extracted["links"], [URL]
                        )

                        reject_invisible_marks(
                            result.extracted["links"][0]
                        )

                        client.complete.assert_awaited_once()
                        sent = client.complete.await_args.kwargs["text"]
                        self.assertNotIn(URL, sent)
                        self.assertNotIn("example.com", sent)
                        counter.assert_called_once_with(sent)

    async def test_internal_rlm_remains_blocked(self):
        for url in (
            f"https://exam{RLM}ple.com/verify",
            f"https://example.com/ver{RLM}ify",
            f"{URL}?ref=ab{RLM}cd",
        ):
            with self.subTest(url=ascii(url)):
                raw = "تحقق من الرابط " + url
                links = extract_message_links(
                    self.shared.scrub(raw)
                )
                self.assertEqual(links, [url])

                with self.assertRaises(ServiceError) as caught:
                    reject_invisible_marks(links[0])

                self.assertEqual(
                    caught.exception.code,
                    "pii_scrub_failed",
                )

    async def test_direct_marked_url_remains_blocked(self):
        for url in (
            RLM + URL,
            URL + RLM,
            RLM + URL + RLM,
        ):
            with self.assertRaises(ServiceError) as caught:
                reject_invisible_marks(url)

            self.assertEqual(
                caught.exception.code,
                "pii_scrub_failed",
            )


    async def test_adjacent_rlm_reaches_link_checker(self):
        contract = ResponseContract(
            Path("/app/openapi.yaml")
        )

        for prefix in PREFIXES:
            for before, after in (
                (RLM, ""),
                ("", RLM),
                (RLM, RLM),
            ):
                raw = prefix + before + URL + after
                links = extract_message_links(
                    self.shared.scrub(raw)
                )

                with patch(
                    "rasid_ai.link_checker.fetch_url",
                    new=AsyncMock(return_value=SimpleNamespace(
                        status=200,
                        redirect_count=0,
                    )),
                ) as fetch, patch(
                    "rasid_ai.link_checker.lookup_threat_sources",
                    new=AsyncMock(return_value=[]),
                ) as feed:
                    result = await check_links(
                        input_url=None,
                        extracted_links=links,
                        feed_client=None,
                        contract=contract,
                        fetch_policy=FetchPolicy(allowed_ports=frozenset({80, 443}), allowed_media_types=frozenset({'text/plain'}), dns_timeout_seconds=1, connect_timeout_seconds=1, exchange_timeout_seconds=1, total_timeout_seconds=2, max_header_bytes=1024, max_body_bytes=64),
                        timeout_seconds=2,
                        feed_timeout_seconds=1,
                        unsafe_link_status="Failed",
                    )

                self.assertEqual(result.status, "Succeeded")
                self.assertIsNone(result.error_code)
                fetch.assert_awaited_once()
                self.assertEqual(fetch.await_args.args[0], URL)
                feed.assert_awaited_once()
                self.assertEqual(feed.await_args.args[0], URL)

    async def test_marked_links_never_reach_network(self):
        contract = ResponseContract(
            Path("/app/openapi.yaml")
        )

        cases = (
            (None, [f"https://exam{RLM}ple.com/verify"]),
            (None, [f"https://example.com/ver{RLM}ify"]),
            (None, [f"{URL}?ref=ab{RLM}cd"]),
            (URL + RLM, []),
            (RLM + URL, []),
        )

        for input_url, links in cases:
            with patch(
                "rasid_ai.link_checker.fetch_url",
                new=AsyncMock(),
            ) as fetch, patch(
                "rasid_ai.link_checker.lookup_threat_sources",
                new=AsyncMock(),
            ) as feed:
                with self.assertRaises(ServiceError) as caught:
                    await check_links(
                        input_url=input_url,
                        extracted_links=links,
                        feed_client=None,
                        contract=contract,
                        fetch_policy=FetchPolicy(allowed_ports=frozenset({80, 443}), allowed_media_types=frozenset({'text/plain'}), dns_timeout_seconds=1, connect_timeout_seconds=1, exchange_timeout_seconds=1, total_timeout_seconds=2, max_header_bytes=1024, max_body_bytes=64),
                        timeout_seconds=2,
                        feed_timeout_seconds=1,
                        unsafe_link_status="Failed",
                    )

                self.assertEqual(
                    caught.exception.code,
                    "pii_scrub_failed",
                )
                fetch.assert_not_called()
                feed.assert_not_called()



    def pipeline_fixture(self):
        contract = ResponseContract(Path("/app/openapi.yaml"))

        client = AsyncMock(spec=LlmClient)
        client.complete.return_value = ProviderReply(
            json.dumps({
                "claims": [],
                "links": [],
                "entities": [],
            }),
            3, 2,
        )

        feed = AsyncMock(spec=ThreatFeedClient)
        feed.lookup.return_value = []

        fetch = AsyncMock(
            return_value=FetchResponse(200, (), b"synthetic")
        )

        policy = FetchPolicy(
            allowed_ports=frozenset({80, 443}),
            allowed_media_types=frozenset({"text/plain"}),
            dns_timeout_seconds=1,
            connect_timeout_seconds=1,
            exchange_timeout_seconds=1,
            total_timeout_seconds=2,
            max_header_bytes=1024,
            max_body_bytes=64,
        )

        message = AsyncMock(wraps=partial(
            analyze_message,
            phone_extractor=lambda text: [],
            scrubber=self.shared.scrub,
            client=client,
            prompt="Synthetic extraction instructions.",
            count_input_tokens=Mock(return_value=3),
            max_output_tokens=10,
            max_retries=0,
            retryable_codes=frozenset(),
        ))

        links = AsyncMock(wraps=partial(
            check_links,
            feed_client=feed,
            contract=contract,
            fetch_policy=policy,
            feed_timeout_seconds=1,
            unsafe_link_status="Failed",
        ))

        writer = AsyncMock(wraps=offline_writer)
        research = AsyncMock(wraps=offline_research)

        pipeline = partial(
            run_text_pipeline,
            contract=contract,
            message_agent=message,
            link_agent=links,
            research_agent=research,
            writer_agent=writer,
            budget=ScanTokenBudget(100),
            timeout_seconds=5,
            scrubber=self.shared.scrub,
        )

        return pipeline, client, feed, fetch, links, writer, research

    async def test_adjacent_rlm_full_pipeline(self):
        for prefix in PREFIXES:
            for before, after in (
                (RLM, ""),
                ("", RLM),
                (RLM, RLM),
            ):
                for suffix in ("", " Follow up"):
                    with self.subTest(
                        prefix=prefix,
                        before=bool(before),
                        after=bool(after),
                        suffix=bool(suffix),
                    ):
                        (
                            pipeline, client, feed, fetch,
                            links, writer, research,
                        ) = self.pipeline_fixture()

                        raw = prefix + before + URL + after + suffix

                        with patch(
                            "rasid_ai.link_checker.fetch_url",
                            new=fetch,
                        ):
                            await pipeline(raw)

                        client.complete.assert_awaited_once()
                        self.assertNotIn(
                            "example.com",
                            client.complete.await_args.kwargs["text"],
                        )

                        links.assert_awaited_once()
                        self.assertEqual(
                            links.await_args.kwargs["extracted_links"],
                            [URL],
                        )

                        fetch.assert_awaited_once()
                        self.assertEqual(fetch.await_args.args[0], URL)

                        feed.lookup.assert_awaited_once_with(
                            url_indicator=URL
                        )

                        research.assert_awaited_once()
                        writer.assert_awaited_once()

                        self.assertEqual(
                            writer.await_args.kwargs["agents"],
                            {
                                "messageAnalyzer": "Succeeded",
                                "linkChecker": "Succeeded",
                                "factResearcher": "Skipped",
                                "verdictWriter": "Succeeded",
                            },
                        )

    async def test_internal_rlm_full_pipeline_fails_closed(self):
        for prefix in PREFIXES:
            for url in (
                f"https://exam{RLM}ple.com/verify",
                f"https://example.com/ver{RLM}ify",
                f"{URL}?ref=ab{RLM}cd",
            ):
                with self.subTest(prefix=prefix, url=ascii(url)):
                    (
                        pipeline, client, feed, fetch,
                        links, writer, research,
                    ) = self.pipeline_fixture()

                    with patch(
                        "rasid_ai.link_checker.fetch_url",
                        new=fetch,
                    ):
                        with self.assertRaises(ServiceError) as caught:
                            await pipeline(prefix + url)

                    self.assertEqual(
                        caught.exception.code,
                        "pii_scrub_failed",
                    )

                    client.complete.assert_awaited_once()
                    self.assertNotIn(
                        "https://",
                        client.complete.await_args.kwargs["text"],
                    )

                    links.assert_awaited_once()
                    fetch.assert_not_called()
                    feed.lookup.assert_not_called()
                    research.assert_not_called()
                    writer.assert_not_called()


if __name__ == "__main__":
    unittest.main()
