"""Run the offline RAG branch of factResearcher with isolated claim failures."""

import asyncio
import math
from dataclasses import dataclass
from typing import Literal

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.fact_research_rag import research_rag_claim
from rasid_ai.sources import build_sources


@dataclass(frozen=True)
class ResearchFailure:
    """Record position and a fixed diagnostic without claim content."""

    position: int
    error_code: str


@dataclass(frozen=True)
class ClaimCitations:
    """Link an input position to retained response-source positions."""

    position: int
    source_indices: tuple[int, ...]
    sources_trimmed: bool


@dataclass(frozen=True, repr=False)
class ResearchEvidence:
    """Scrubbed evidence tied to a claim and retained source."""

    position: int
    retrieval_index: int
    source_index: int
    text: str

    def __repr__(self):
        return "<ResearchEvidence content redacted>"


@dataclass(frozen=True, repr=False)
class FactResearchResult:
    """Internal RAG result; external Fact Check integration remains pending."""

    status: Literal["Succeeded", "Failed", "Skipped"]
    sources: list[dict]
    failures: list[ResearchFailure]
    error_code: str | None = None
    citations: tuple[ClaimCitations, ...] = ()
    evidence: tuple[ResearchEvidence, ...] = ()

    def __repr__(self):
        return "<FactResearchResult content redacted>"


async def research_facts(
    claims,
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
    """Process RAG claims within one caller-supplied deadline.

    Succeeded describes execution of this RAG branch, not claim truth,
    evidence sufficiency or completion of the Fact Check branch.
    Claims are processed in input order. No retries are introduced.
    """
    if (
        type(claims) is not list
        or any(not isinstance(c, str) or not c.strip() for c in claims)
        or type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds) or timeout_seconds <= 0
        or type(limit) is not int or limit <= 0
        or not callable(select_evidence)
        or (
            score_threshold is not None
            and (
                type(score_threshold) not in (int, float)
                or not math.isfinite(score_threshold)
            )
        )
    ):
        raise ServiceError("internal_error")

    if not claims:
        return FactResearchResult("Skipped", [], [])

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds
    descriptors = []
    failures = []
    claim_sources = []

    def result(error_code=None):
        sources = build_sources(
            contract, descriptors, list(range(len(descriptors))),
            user_reports_title=user_reports_title,
        )
        def source_key(source):
            return (source["type"], source["url"] or source["title"])

        retained = {
            source_key(source): index
            for index, source in enumerate(sources)
        }
        citations = []
        evidence = []
        for position, selected, selected_texts, locally_trimmed in claim_sources:
            keys = tuple(dict.fromkeys(source_key(s) for s in selected))
            citations.append(ClaimCitations(
                position,
                tuple(retained[key] for key in keys if key in retained),
                locally_trimmed or any(key not in retained for key in keys),
            ))
            for item in selected_texts:
                source_key_value = source_key(selected[item.source_index])
                if source_key_value in retained:
                    evidence.append(ResearchEvidence(
                        position, item.retrieval_index,
                        retained[source_key_value], item.text,
                    ))
        if loop.time() >= deadline:
            error_code = "ai_timeout"
        code = error_code or (failures[0].error_code if failures else None)
        return FactResearchResult(
            "Failed" if code else "Succeeded",
            sources, list(failures), code, tuple(citations), tuple(evidence),
        )

    # Snapshot the input list so caller mutation cannot change iteration.
    for position, claim in enumerate(tuple(claims)):
        remaining = deadline - loop.time()
        if remaining <= 0:
            return result("ai_timeout")

        code = None
        try:
            async with asyncio.timeout(remaining):
                found = await research_rag_claim(
                    claim,
                    contract=contract,
                    scrubber=scrubber,
                    embed_query=embed_query,
                    retriever=retriever,
                    select_evidence=select_evidence,
                    source_is_approved=source_is_approved,
                    evidence_scrubber=evidence_scrubber,
                    limit=limit,
                    score_threshold=score_threshold,
                    timeout_seconds=remaining,
                    user_reports_title=user_reports_title,
                )
            descriptors.extend(found.sources)
            claim_sources.append((
                position, found.sources, found.evidence, found.sources_trimmed
            ))
        except asyncio.CancelledError:
            raise
        except InvalidModelOutput:
            raise
        except ServiceError as error:
            if error.code in ("pii_scrub_failed", "rate_limited"):
                raise
            code = error.code
        except TimeoutError:
            code = "ai_timeout"
        except Exception:
            code = "internal_error"

        if code:
            failures.append(ResearchFailure(position, code))
        if loop.time() >= deadline:
            return result("ai_timeout")

    return result()
