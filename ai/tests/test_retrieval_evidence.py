"""Verify source linkage with fictional governed-data substitutes."""

import asyncio
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock

from rasid_ai.embeddings_config import EmbeddingsConfig
from rasid_ai.errors import ServiceError
from rasid_ai.retrieval_evidence import (
    assemble_retrieval_response,
    build_retrieval_sources,
    retrieve_claim_evidence,
)
from rasid_ai.retrieval_payload import (
    REQUIRED_PAYLOAD_FIELDS, RetrievalPayloadContract,
)
from rasid_ai.retrieval_vectors import RetrievalValidationError
from rasid_ai.retriever import ReadOnlyRetrievalAdapter, Retriever
from rasid_ai.response_contract import ResponseContract

ROOT = Path(__file__).resolve().parents[1]


class RetrievalEvidenceTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "fictional-schema.json"

        # Fictional types and licenses do not establish a DE contract.
        path.write_text(json.dumps({
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "required": sorted(REQUIRED_PAYLOAD_FIELDS),
            "properties": {
                name: {"type": "string"}
                for name in REQUIRED_PAYLOAD_FIELDS if name != "url"
            },
        }), encoding="utf-8")

        self.payload = {
            name: "fictional" for name in REQUIRED_PAYLOAD_FIELDS
        }
        self.payload.update(
            sourceType="KnowledgeBase",
            title="Fictional approved source",
            url=None,
            sourceName="fictional-approved",
            license="fictional-display-license",
        )
        self.payload["internal_fixture_id"] = "FICTIONAL_PRIVATE_ID"

        self.adapter = AsyncMock(spec=ReadOnlyRetrievalAdapter)
        self.adapter.get_vector_size.return_value = 3
        self.adapter.query_payloads.return_value = [self.payload]
        self.retriever = Retriever(
            EmbeddingsConfig("fictional-model", 3, model_id="fictional/model", version="fictional-revision"),
            RetrievalPayloadContract(path),
            self.adapter,
        )
        await self.retriever.prepare(
            model_dimension=3, timeout_seconds=1
        )
        self.embed = AsyncMock(return_value=[1, 0, -1])
        self.scrubber = Mock(return_value="Fictional scrubbed claim.")
        self.contract = ResponseContract(ROOT / "openapi.yaml")

    def approved(self, payload):
        return (
            payload["sourceName"] == "fictional-approved"
            and payload["license"] == "fictional-display-license"
        )

    async def retrieve(self, **overrides):
        options = dict(
            scrubber=self.scrubber,
            embed_query=self.embed,
            retriever=self.retriever,
            limit=12,
            score_threshold=None,
            timeout_seconds=1,
        )
        options.update(overrides)
        return await retrieve_claim_evidence(
            "FICTIONAL_PRIVATE_CLAIM", **options
        )

    def sources(self, batch, indices, **overrides):
        options = dict(source_is_approved=self.approved)
        options.update(overrides)
        return build_retrieval_sources(
            self.contract, batch, batch.select(indices), **options
        )

    async def test_scrubbed_claim_retrieves_and_assembles_only_public_source_fields(self):
        batch = await self.retrieve()
        self.embed.assert_awaited_once_with("Fictional scrubbed claim.")
        self.assertEqual(
            self.adapter.query_payloads.await_args.kwargs["alias"],
            "claims_current",
        )
        fields = json.loads(
            (ROOT / "stub-responses/safe.json").read_text(encoding="utf-8")
        )
        fields["sources"] = [{
            "type": "KnowledgeBase",
            "title": "Invented model source",
            "url": None,
        }]
        result = assemble_retrieval_response(
            self.contract, fields,
            input_type="text",
            batch=batch,
            selection=batch.select([0]),
            source_is_approved=self.approved,
        )
        self.assertEqual(result["sources"], [{
            "type": "KnowledgeBase",
            "title": "Fictional approved source",
            "url": None,
        }])
        self.assertNotIn("FICTIONAL_PRIVATE_ID", json.dumps(result))
        self.assertNotIn(
            "FICTIONAL_PRIVATE_ID", repr(batch) + repr(batch.select([0]))
        )

    async def test_rejected_source_cannot_be_selected(self):
        rejected = {**self.payload, "sourceName": "fictional-rejected"}
        self.adapter.query_payloads.return_value = [self.payload, rejected]
        batch = await self.retrieve()
        self.assertEqual(len(self.sources(batch, [0])), 1)
        with self.assertRaises(ServiceError) as caught:
            self.sources(batch, [0, 1])
        self.assertEqual(str(caught.exception), "internal_error")
        self.assertIsNone(caught.exception.__context__)

    async def test_other_request_selection_is_rejected(self):
        first = await self.retrieve()
        second = await self.retrieve()
        with self.assertRaises(ServiceError):
            build_retrieval_sources(
                self.contract, second, first.select([0]),
                source_is_approved=self.approved,
            )

    async def test_unknown_boolean_and_negative_indices_are_rejected(self):
        batch = await self.retrieve()
        for indices in ([1], [-1], [True], ["0"], "0"):
            with self.subTest(indices=indices):
                with self.assertRaises(ServiceError):
                    batch.select(indices)

    async def test_snapshots_and_approval_inputs_do_not_mutate_sources(self):
        batch = await self.retrieve()
        self.payload["title"] = "Changed adapter payload"

        def mutating_approval(payload):
            payload["title"] = "Injected policy title"
            return True

        sources = self.sources(
            batch, [0], source_is_approved=mutating_approval
        )
        self.assertEqual(
            sources[0]["title"], "Fictional approved source"
        )
        sources[0]["title"] = "Changed response"
        self.assertEqual(
            self.sources(batch, [0])[0]["title"],
            "Fictional approved source",
        )

    async def test_missing_failed_or_nonboolean_approval_is_rejected(self):
        batch = await self.retrieve()
        for policy in (
            None,
            lambda payload: False,
            lambda payload: "yes",
            Mock(side_effect=RuntimeError("FICTIONAL_PRIVATE_POLICY")),
        ):
            with self.subTest(missing=policy is None):
                with self.assertRaises(ServiceError) as caught:
                    self.sources(batch, [0], source_is_approved=policy)
                self.assertEqual(str(caught.exception), "internal_error")
                self.assertIsNone(caught.exception.__context__)

    async def test_empty_retrieval_requires_no_source_approval(self):
        self.adapter.query_payloads.return_value = []
        batch = await self.retrieve()
        self.assertEqual(
            self.sources(batch, [], source_is_approved=None), []
        )

    async def test_duplicates_are_removed_before_the_eight_source_limit(self):
        self.adapter.query_payloads.return_value = [
            {**self.payload, "title": f"Fictional source {i}"}
            for i in range(9)
        ]
        batch = await self.retrieve()
        sources = self.sources(batch, [0, 0] + list(range(1, 9)))
        self.assertEqual(
            [s["title"] for s in sources],
            [f"Fictional source {i}" for i in range(8)],
        )

    async def test_user_reports_require_generic_title_and_null_url(self):
        self.adapter.query_payloads.return_value = [{
            **self.payload,
            "sourceType": "UserReports",
            "title": "FICTIONAL_PRIVATE_REPORT",
        }]
        batch = await self.retrieve()
        with self.assertRaises(ServiceError):
            self.sources(batch, [0], user_reports_title="private")
        default = self.sources(batch, [0])
        self.assertIsNone(default[0]["url"])
        result = self.sources(
            batch, [0], user_reports_title="بلاغات مستخدمين مجهولي الهوية تمت مراجعتها"
        )
        self.assertEqual(result, [{
            "type": "UserReports",
            "title": "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها",
            "url": None,
        }])

    async def test_failed_scrub_prevents_embedding_and_retrieval(self):
        with self.assertRaises(ServiceError) as caught:
            await self.retrieve(scrubber=None)
        self.assertEqual(caught.exception.code, "pii_scrub_failed")
        self.embed.assert_not_called()
        self.adapter.query_payloads.assert_not_called()

    async def test_deadline_cancels_embedding_before_retrieval(self):
        async def blocked(text):
            await asyncio.Event().wait()

        with self.assertRaises(ServiceError) as caught:
            await self.retrieve(
                embed_query=blocked, timeout_seconds=0.01
            )
        self.assertEqual(caught.exception.code, "ai_timeout")
        self.adapter.query_payloads.assert_not_called()

    async def test_cancellation_is_preserved(self):
        self.embed.side_effect = asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await self.retrieve()
        self.adapter.query_payloads.assert_not_called()

    async def test_invalid_embedding_vector_never_reaches_adapter(self):
        self.embed.return_value = [1, float("nan"), 0]
        with self.assertRaises(RetrievalValidationError):
            await self.retrieve()
        self.adapter.query_payloads.assert_not_called()

    async def test_expired_scrub_time_prevents_embedding(self):
        def slow_scrub(text):
            time.sleep(0.02)
            return "Fictional scrubbed claim."

        with self.assertRaises(ServiceError) as caught:
            await self.retrieve(
                scrubber=slow_scrub, timeout_seconds=0.005
            )
        self.assertEqual(caught.exception.code, "ai_timeout")
        self.embed.assert_not_called()
        self.adapter.query_payloads.assert_not_called()

    async def test_mixed_source_types_follow_public_url_rules(self):
        values = [
            ("ThreatFeed", "https://feed.example/public-source"),
            ("FactCheck", None),
            ("KnowledgeBase", None),
            ("ModelAnalysis", None),
            ("UserReports", None),
        ]
        self.adapter.query_payloads.return_value = [
            {**self.payload, "sourceType": kind, "url": url}
            for kind, url in values
        ]
        batch = await self.retrieve()
        sources = self.sources(
            batch, list(range(5)),
            user_reports_title="بلاغات مستخدمين مجهولي الهوية تمت مراجعتها",
        )
        self.assertEqual(
            [(s["type"], s["url"]) for s in sources], values
        )

        self.adapter.query_payloads.return_value = [{
            **self.payload, "sourceType": "ThreatFeed", "url": None,
        }]
        invalid = await self.retrieve()
        with self.assertRaises(ServiceError):
            self.sources(invalid, [0])



    async def test_unicode_marks_prevent_embedding_and_retrieval(self):
        from test_unicode_privacy import EXPECTED_CODES

        for sample in (
            "Contact synthetic@example.com",
            "تواصل عبر synthetic@example.com",
            "Rasid تواصل synthetic@example.com",
        ):
            for code in EXPECTED_CODES:
                with self.assertRaises(ServiceError) as error:
                    await retrieve_claim_evidence(
                        sample + chr(code),
                        scrubber=self.scrubber,
                        embed_query=self.embed,
                        retriever=self.retriever,
                        limit=12,
                        score_threshold=None,
                        timeout_seconds=1,
                    )

                self.assertEqual(
                    error.exception.code, "pii_scrub_failed"
                )

        self.scrubber.assert_not_called()
        self.embed.assert_not_called()
        self.adapter.query_payloads.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
