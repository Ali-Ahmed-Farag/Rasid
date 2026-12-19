"""Verify alias-only retrieval using a read-only adapter substitute."""

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from rasid_ai.embeddings_config import EmbeddingsConfig, EmbeddingsConfigError
from rasid_ai.retrieval_payload import (
    REQUIRED_PAYLOAD_FIELDS,
    RetrievalPayloadContract,
)
from rasid_ai.retrieval_vectors import RetrievalValidationError
from rasid_ai.retriever import ReadOnlyRetrievalAdapter, Retriever


class RetrieverTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "fictional-schema.json"
        path.write_text(json.dumps({
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "object",
            "properties": {"text": {"type": "string"}},
        }), encoding="utf-8")
        self.payload = {
            name: "fictional-fixture" for name in REQUIRED_PAYLOAD_FIELDS
        }
        self.payload["url"] = None
        self.adapter = AsyncMock(spec=ReadOnlyRetrievalAdapter)
        self.adapter.get_vector_size.return_value = 3
        self.adapter.query_payloads.return_value = [self.payload]
        self.retriever = Retriever(
            EmbeddingsConfig("fictional-test-model", 3, model_id="fictional/model", version="fictional-revision"),
            RetrievalPayloadContract(path),
            self.adapter,
        )

    async def prepare(self):
        await self.retriever.prepare(model_dimension=3, timeout_seconds=1)

    async def retrieve(self, **overrides):
        arguments = dict(limit=2, score_threshold=None, timeout_seconds=1)
        arguments.update(overrides)
        return await self.retriever.retrieve([1, 0, -1], **arguments)

    async def test_reads_only_through_fixed_alias(self):
        await self.prepare()
        result = await self.retrieve()
        self.adapter.get_vector_size.assert_awaited_once_with(
            alias="claims_current"
        )
        self.adapter.query_payloads.assert_awaited_once_with(
            alias="claims_current",
            vector=(1.0, 0.0, -1.0),
            limit=2,
            score_threshold=None,
        )
        self.assertEqual(result, [self.payload])
        result[0]["title"] = "Changed"
        self.assertEqual(self.payload["title"], "fictional-fixture")

    async def test_query_before_prepare_is_rejected(self):
        with self.assertRaises(RetrievalValidationError):
            await self.retrieve()
        self.adapter.query_payloads.assert_not_called()

    async def test_model_mismatch_prevents_adapter_calls(self):
        with self.assertRaises(EmbeddingsConfigError):
            await self.retriever.prepare(
                model_dimension=2, timeout_seconds=1
            )
        self.adapter.get_vector_size.assert_not_called()
        self.adapter.query_payloads.assert_not_called()

    async def test_collection_mismatch_prevents_queries(self):
        self.adapter.get_vector_size.return_value = 2
        with self.assertRaises(EmbeddingsConfigError):
            await self.prepare()
        with self.assertRaises(RetrievalValidationError):
            await self.retrieve()
        self.adapter.query_payloads.assert_not_called()

    async def test_invalid_payload_fails_entire_result(self):
        await self.prepare()
        self.adapter.query_payloads.return_value = [
            self.payload, {"text": "fictional-incomplete"}
        ]
        with self.assertRaises(RetrievalValidationError):
            await self.retrieve()

    async def test_invalid_policy_prevents_query(self):
        await self.prepare()
        for options in (
            {"limit": True}, {"limit": 0},
            {"score_threshold": float("nan")},
            {"timeout_seconds": 0},
        ):
            with self.subTest(options=options):
                with self.assertRaises(RetrievalValidationError):
                    await self.retrieve(**options)
        self.adapter.query_payloads.assert_not_called()

    async def test_empty_retrieval_is_valid(self):
        await self.prepare()
        self.adapter.query_payloads.return_value = []
        self.assertEqual(await self.retrieve(), [])


    async def test_query_timeout(self):
        await self.prepare()

        async def blocked_query(**kwargs):
            await asyncio.Event().wait()

        self.adapter.query_payloads.side_effect = blocked_query
        with self.assertRaises(RetrievalValidationError):
            await self.retrieve(timeout_seconds=0.01)

    async def test_prepare_timeout_keeps_queries_disabled(self):
        async def blocked_metadata(**kwargs):
            await asyncio.Event().wait()

        self.adapter.get_vector_size.side_effect = blocked_metadata
        with self.assertRaises(RetrievalValidationError):
            await self.retriever.prepare(
                model_dimension=3, timeout_seconds=0.01
            )
        with self.assertRaises(RetrievalValidationError):
            await self.retrieve()
        self.adapter.query_payloads.assert_not_called()

    async def test_query_cancellation_is_preserved(self):
        await self.prepare()
        self.adapter.query_payloads.side_effect = asyncio.CancelledError()
        with self.assertRaises(asyncio.CancelledError):
            await self.retrieve()

    async def test_adapter_error_is_sanitized(self):
        await self.prepare()
        self.adapter.query_payloads.side_effect = RuntimeError(
            "fictional-private-adapter-sentinel"
        )
        with self.assertRaises(RetrievalValidationError) as caught:
            await self.retrieve()
        self.assertEqual(
            str(caught.exception), "Retrieval data validation failed."
        )
        self.assertIsNone(caught.exception.__context__)

    async def test_failed_reprepare_revokes_previous_readiness(self):
        await self.prepare()
        self.adapter.get_vector_size.return_value = 2
        with self.assertRaises(EmbeddingsConfigError):
            await self.prepare()
        with self.assertRaises(RetrievalValidationError):
            await self.retrieve()
        self.adapter.query_payloads.assert_not_called()

    async def test_adapter_cannot_return_more_than_requested(self):
        await self.prepare()
        self.adapter.query_payloads.return_value = [self.payload] * 3
        with self.assertRaises(RetrievalValidationError):
            await self.retrieve(limit=2)

    async def test_invalid_query_vector_never_reaches_adapter(self):
        await self.prepare()
        with self.assertRaises(RetrievalValidationError):
            await self.retriever.retrieve(
                [1, 2], limit=2,
                score_threshold=None, timeout_seconds=1,
            )
        self.adapter.query_payloads.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
