"""Research one claim through request-local retrieval and source approval."""

import asyncio
import math
from dataclasses import dataclass

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.retrieval_evidence import (
    build_retrieval_handoff,
    SelectedEvidence,
    retrieve_claim_evidence,
)


@dataclass(frozen=True, repr=False)
class RagClaimResult:
    """Internal RAG component result, not a verdict or public API envelope."""

    sources: list[dict]
    evidence: tuple[SelectedEvidence, ...] = ()
    sources_trimmed: bool = False

    def __repr__(self):
        return "<RagClaimResult content redacted>"


async def research_rag_claim(
    claim,
    *,
    contract,
    scrubber,
    embed_query,
    retriever,
    select_evidence,
    source_is_approved,
    limit,
    score_threshold,
    timeout_seconds,
    user_reports_title=None,
    evidence_scrubber=None,
):
    """Apply explicit trusted selection policy to this call's retrieval batch.

    Selection policy receives an opaque batch and returns batch.select(indices).
    Its ranking and relevance policy require separate evaluation.
    No external Fact Check lookup or final agent status is implemented here.
    """
    if (
        not isinstance(claim, str) or not claim.strip()
        or not callable(select_evidence)
        or type(limit) is not int or limit <= 0
        or type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds) or timeout_seconds <= 0
        or (
            score_threshold is not None
            and (
                type(score_threshold) not in (int, float)
                or not math.isfinite(score_threshold)
            )
        )
    ):
        raise ServiceError("internal_error")

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds
    batch = await retrieve_claim_evidence(
        claim,
        scrubber=scrubber,
        embed_query=embed_query,
        retriever=retriever,
        limit=limit,
        score_threshold=score_threshold,
        timeout_seconds=timeout_seconds,
    )
    if loop.time() >= deadline:
        raise ServiceError("ai_timeout")

    failed = False
    selection = None
    try:
        selection = select_evidence(batch)
    except (InvalidModelOutput, ServiceError):
        raise
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    if loop.time() >= deadline:
        raise ServiceError("ai_timeout")

    handoff = build_retrieval_handoff(
        contract,
        batch,
        selection,
        source_is_approved=source_is_approved,
        evidence_scrubber=evidence_scrubber,
        user_reports_title=user_reports_title,
    )
    if loop.time() >= deadline:
        raise ServiceError("ai_timeout")
    return RagClaimResult(
        handoff.sources, handoff.evidence, handoff.sources_trimmed
    )
