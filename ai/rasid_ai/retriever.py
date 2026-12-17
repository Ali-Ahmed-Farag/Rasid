"""Retrieve validated payloads through a read-only, alias-bound adapter."""

import asyncio
import math
from typing import Protocol

from rasid_ai.embeddings_config import EmbeddingsConfig, verify_vector_size
from rasid_ai.retrieval_payload import RetrievalPayloadContract
from rasid_ai.retrieval_vectors import (
    RetrievalValidationError,
    validate_query_vector,
    verify_retrieval_dimensions,
)


READ_ALIAS = "claims_current"


class ReadOnlyRetrievalAdapter(Protocol):
    """Internal adapter boundary; not a REST/gRPC wire contract."""

    async def get_vector_size(self, *, alias: str) -> int:
        """Read actual vector dimensions through the alias."""
        ...

    async def query_payloads(
        self,
        *,
        alias: str,
        vector: tuple[float, ...],
        limit: int,
        score_threshold: float | None,
    ) -> list[dict]:
        """Return payloads from actual retrieval without writing data."""
        ...


def _valid_timeout(value) -> bool:
    return (
        type(value) in (int, float)
        and math.isfinite(value)
        and value > 0
    )


class Retriever:
    """Use only claims_current; expose no collection or alias write methods."""

    def __init__(
        self,
        config: EmbeddingsConfig,
        payload_contract: RetrievalPayloadContract,
        adapter: ReadOnlyRetrievalAdapter,
    ):
        self._config = config
        self._payload_contract = payload_contract
        self._adapter = adapter
        self._ready = False

    async def prepare(
        self,
        *,
        model_dimension: int,
        timeout_seconds: float,
    ) -> None:
        """Verify real model and alias dimensions before retrieval is enabled."""
        self._ready = False
        if not _valid_timeout(timeout_seconds):
            raise RetrievalValidationError()

        # Reject a model mismatch before any adapter call.
        verify_vector_size(self._config, model_dimension)
        failed = False
        try:
            dimension = await asyncio.wait_for(
                self._adapter.get_vector_size(alias=READ_ALIAS),
                timeout=timeout_seconds,
            )
        except asyncio.CancelledError:
            raise
        except Exception:
            failed = True

        if failed:
            raise RetrievalValidationError() from None

        verify_retrieval_dimensions(
            self._config,
            model_dimension=model_dimension,
            collection_dimension=dimension,
        )
        self._ready = True

    async def retrieve(
        self,
        vector: list[float],
        *,
        limit: int,
        score_threshold: float | None,
        timeout_seconds: float,
    ) -> list[dict]:
        """Return validated payloads without choosing search defaults."""
        if (
            not self._ready
            or type(limit) is not int or limit <= 0
            or not _valid_timeout(timeout_seconds)
            or (
                score_threshold is not None
                and (
                    type(score_threshold) not in (int, float)
                    or not math.isfinite(score_threshold)
                )
            )
        ):
            raise RetrievalValidationError()

        checked_vector = validate_query_vector(vector, config=self._config)
        failed = False
        result = None
        try:
            payloads = await asyncio.wait_for(
                self._adapter.query_payloads(
                    alias=READ_ALIAS,
                    vector=checked_vector,
                    limit=limit,
                    score_threshold=score_threshold,
                ),
                timeout=timeout_seconds,
            )
            if type(payloads) is not list or len(payloads) > limit:
                raise ValueError("Invalid retrieval result.")
            result = [
                self._payload_contract.validate(payload)
                for payload in payloads
            ]
        except asyncio.CancelledError:
            raise
        except Exception:
            failed = True

        if failed:
            raise RetrievalValidationError() from None
        return result
