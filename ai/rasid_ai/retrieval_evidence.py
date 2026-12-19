"""Bind validated retrieval results to request-local source selections."""

import asyncio
import copy
import json
import math

from rasid_ai.errors import ServiceError
from rasid_ai.pii_gate import scrub_text
from rasid_ai.retrieval_vectors import RetrievalValidationError
from rasid_ai.response_assembler import assemble_response
from rasid_ai.sources import build_sources


class _EvidenceBatch:
    __slots__ = ("_items",)

    def __init__(self, payloads):
        self._items = tuple(
            json.dumps(item, allow_nan=False) for item in payloads
        )

    def __repr__(self):
        return "<RetrievalEvidence content redacted>"

    def select(self, indices):
        if type(indices) is not list or any(
            type(index) is not int or not 0 <= index < len(self._items)
            for index in indices
        ):
            raise ServiceError("internal_error")
        return _EvidenceSelection(self, tuple(indices))


class _EvidenceSelection:
    __slots__ = ("_batch", "_indices")

    def __init__(self, batch, indices):
        self._batch = batch
        self._indices = indices

    def __repr__(self):
        return "<EvidenceSelection content redacted>"


async def retrieve_claim_evidence(
    claim, *, scrubber, embed_query, retriever,
    limit, score_threshold, timeout_seconds,
):
    """Scrub before local embedding and retrieve through the prepared retriever.

    embed_query must be an asynchronous local embedding implementation.
    Real model identity/offline loading and DE schema approval are separate
    prerequisites. No provider or embedding fallback is selected here.
    """
    if (
        type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds) or timeout_seconds <= 0
    ):
        raise ServiceError("internal_error")

    deadline = asyncio.get_running_loop().time() + timeout_seconds
    cleaned = scrub_text(claim, scrubber)
    remaining = deadline - asyncio.get_running_loop().time()
    if remaining <= 0:
        raise ServiceError("ai_timeout")

    error_code = None
    try:
        async with asyncio.timeout(remaining):
            vector = await embed_query(cleaned)
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TimeoutError()

            payloads = await retriever.retrieve(
                vector,
                limit=limit,
                score_threshold=score_threshold,
                timeout_seconds=remaining,
            )
            batch = _EvidenceBatch(payloads)
            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError()
            return batch

    except asyncio.CancelledError:
        raise
    except (ServiceError, RetrievalValidationError):
        raise
    except TimeoutError:
        error_code = "ai_timeout"
    except Exception:
        error_code = "internal_error"

    raise ServiceError(error_code) from None


def build_retrieval_sources(
    contract, batch, selection, *, source_is_approved,
    user_reports_title=None,
):
    """Project selected payloads after an explicit trusted approval check.

    The callback must enforce real provenance, license and display permission.
    It receives a detached payload. A true test callback proves no real rights.
    Selected rejection fails this source operation, matching build_sources.
    No public evidence ID or DE payload schema is introduced.
    """
    failed = False
    result = None
    try:
        if (
            type(batch) is not _EvidenceBatch
            or type(selection) is not _EvidenceSelection
            or selection._batch is not batch
        ):
            raise ValueError("Selection belongs to a different retrieval.")

        descriptors = []
        for index in selection._indices:
            if type(index) is not int or not 0 <= index < len(batch._items):
                raise ValueError("Invalid evidence selection.")

            payload = json.loads(batch._items[index])
            if (
                not callable(source_is_approved)
                or source_is_approved(copy.deepcopy(payload)) is not True
            ):
                raise ValueError("Source is not approved for display.")

            descriptors.append({
                "type": payload["sourceType"],
                "title": payload["title"],
                "url": payload["url"],
            })

        result = build_sources(
            contract,
            descriptors,
            list(range(len(descriptors))),
            user_reports_title=user_reports_title,
        )
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return result


def assemble_retrieval_response(
    contract, fields, *, input_type, batch, selection,
    source_is_approved, user_reports_title=None,
):
    """Pass only approved public descriptors to the existing response assembler."""
    sources = build_retrieval_sources(
        contract, batch, selection,
        source_is_approved=source_is_approved,
        user_reports_title=user_reports_title,
    )
    return assemble_response(
        contract, fields,
        input_type=input_type,
        retrieved_evidence=sources,
        selected_indices=list(range(len(sources))),
        user_reports_title=user_reports_title,
    )
