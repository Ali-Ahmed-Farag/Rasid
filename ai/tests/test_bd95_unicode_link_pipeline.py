"""Exercise all BD-95 marks through mocked pipeline boundaries."""

from test_bd95_rlm_links import (
    BD95RlmLinkTests as _Base,
    PREFIXES,
    URL,
    ServiceError,
    ResponseContract,
    Path,
    AsyncMock,
    patch,
    FetchPolicy,
    check_links,
)

from rasid_ai.unicode_privacy import BLOCKED_MARKS


class BD95UnicodePipelineTests(_Base):
    async def test_adjacent_unicode_full_pipeline_all_marks(self):
        for mark in sorted(BLOCKED_MARKS):
            for prefix in PREFIXES:
                for before, after in (
                    (mark, ""),
                    ("", mark),
                    (mark, mark),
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

    async def test_internal_unicode_full_pipeline_fails_closed_all_marks(self):
        for mark in sorted(BLOCKED_MARKS):
            for prefix in PREFIXES:
                for url in (
                    f"https://exam{mark}ple.com/verify",
                    f"https://example.com/ver{mark}ify",
                    f"{URL}?ref=ab{mark}cd",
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

    async def test_marked_links_never_reach_network_all_marks(self):
        for mark in sorted(BLOCKED_MARKS):
            contract = ResponseContract(
                Path("/app/openapi.yaml")
            )

            cases = (
                (None, [f"https://exam{mark}ple.com/verify"]),
                (None, [f"https://example.com/ver{mark}ify"]),
                (None, [f"{URL}?ref=ab{mark}cd"]),
                (URL + mark, []),
                (mark + URL, []),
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

del _Base
