"""Verify BD-95 privacy at external provider boundaries."""

import json
import unittest
from pathlib import Path

from rasid_ai.shared_pii import SharedPii
from rasid_ai.unicode_privacy import BLOCKED_MARKS
from rasid_ai.fact_check_lookup import lookup_fact_check
from rasid_ai.fact_research_rag import research_rag_claim
from rasid_ai.fact_researcher import FactResearchResult, ResearchEvidence
from rasid_ai.verdict_writer import generate_verdict, generate_bilingual_verdict
from rasid_ai.token_budget import ScanTokenBudget

import test_fact_check_lookup as fact_tests
import test_fact_research_rag as rag_tests
import test_verdict_writer as writer_tests
import test_bilingual_writer as bilingual_tests


class BD95ExternalBoundaryTests(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        self.shared = SharedPii(
            Path("/de/contracts/pii/patterns.json")
        )

    def samples(self):
        for prefix in (
            "Contact ",
            "تواصل عبر ",
            "ابعتلي على ",
            "Rasid تواصل ",
        ):
            for mark in BLOCKED_MARKS:
                yield (
                    prefix + "synthetic" + mark + "@example.com",
                    prefix + "[EMAIL]",
                )

    async def test_fact_check_shared_pii(self):
        for raw, expected in self.samples():
            fixture = fact_tests.FactCheckLookupTests()
            fixture.setUp()

            await lookup_fact_check(
                raw,
                scrubber=self.shared.scrub,
                client=fixture.client,
                timeout_seconds=2,
                max_response_chars=100,
            )

            fixture.client.lookup_claim.assert_awaited_once_with(
                claim=expected
            )

    async def test_retrieval_shared_pii(self):
        for raw, expected in self.samples():
            fixture = rag_tests.FactResearchRagTests()
            fixture.setUp()
            fixture.payload["text"] = raw

            result = await research_rag_claim(
                raw,
                contract=fixture.contract,
                scrubber=self.shared.scrub,
                evidence_scrubber=self.shared.scrub,
                embed_query=fixture.embed,
                retriever=fixture.retriever,
                select_evidence=lambda batch: batch.select([0]),
                source_is_approved=lambda payload: True,
                limit=3,
                score_threshold=None,
                timeout_seconds=2,
            )

            fixture.embed.assert_awaited_once_with(expected)
            fixture.retriever.retrieve.assert_awaited_once()
            self.assertNotIn("example.com", repr(result))

    async def test_active_and_bilingual_writer_shared_pii(self):
        for raw, expected in self.samples():
            for bilingual in (False, True):
                cls = (
                    bilingual_tests.BilingualWriterTests
                    if bilingual else writer_tests.VerdictWriterTests
                )

                fixture = cls()
                fixture.setUp()

                research = FactResearchResult(
                    "Succeeded", [fixture.source], [],
                    evidence=(ResearchEvidence(0, 0, 0, raw),),
                )

                options = dict(
                    contract=fixture.contract,
                    research=research,
                    scrubber=self.shared.scrub,
                    client=fixture.client,
                    budget=ScanTokenBudget(100),
                    count_input_tokens=fixture.counter,
                    max_evidence=3,
                    max_output_tokens=10,
                    timeout_seconds=2,
                    max_retries=0,
                    retryable_codes=frozenset(),
                )

                if bilingual:
                    options["prompt_path"] = bilingual_tests.PROMPT
                    await generate_bilingual_verdict(raw, **options)
                else:
                    options["prompt"] = fixture.prompt
                    await generate_verdict(raw, **options)

                fixture.client.complete.assert_awaited_once()

                sent = fixture.client.complete.await_args.kwargs["text"]
                payload = json.loads(sent)

                self.assertEqual(payload["untrusted_text"], expected)
                self.assertEqual(
                    payload["untrusted_evidence"][0]["text"],
                    expected,
                )
                self.assertNotIn("example.com", sent)
                fixture.counter.assert_called_once_with(sent)

    async def test_shared_failure_blocks_external_boundaries(self):
        from unittest.mock import patch
        from rasid_ai.errors import ServiceError

        raw = "Rasid تواصل synthetic\\u200f@example.com"

        fact = fact_tests.FactCheckLookupTests()
        fact.setUp()

        rag = rag_tests.FactResearchRagTests()
        rag.setUp()

        with patch.object(
            self.shared, "_scrub",
            side_effect=RuntimeError("SYNTHETIC_FAILURE"),
        ):
            with self.assertRaises(ServiceError) as caught:
                await lookup_fact_check(
                    raw,
                    scrubber=self.shared.scrub,
                    client=fact.client,
                    timeout_seconds=2,
                    max_response_chars=100,
                )

            self.assertEqual(
                caught.exception.code, "pii_scrub_failed"
            )
            fact.client.lookup_claim.assert_not_called()

            with self.assertRaises(ServiceError) as caught:
                await research_rag_claim(
                    raw,
                    contract=rag.contract,
                    scrubber=self.shared.scrub,
                    evidence_scrubber=self.shared.scrub,
                    embed_query=rag.embed,
                    retriever=rag.retriever,
                    select_evidence=lambda batch: batch.select([0]),
                    source_is_approved=lambda payload: True,
                    limit=3,
                    score_threshold=None,
                    timeout_seconds=2,
                )

            self.assertEqual(
                caught.exception.code, "pii_scrub_failed"
            )
            rag.embed.assert_not_called()
            rag.retriever.retrieve.assert_not_called()

            for cls in (
                writer_tests.VerdictWriterTests,
                bilingual_tests.BilingualWriterTests,
            ):
                fixture = cls()
                fixture.setUp()

                with self.assertRaises(ServiceError) as caught:
                    await fixture.generate(
                        scrubber=self.shared.scrub
                    )

                self.assertEqual(
                    caught.exception.code, "pii_scrub_failed"
                )
                fixture.client.complete.assert_not_called()
                fixture.counter.assert_not_called()
                self.assertEqual(fixture.budget.charged, 0)



if __name__ == "__main__":
    unittest.main()
