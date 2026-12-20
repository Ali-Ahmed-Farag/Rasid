"""Build approved, scrubbed Fact Check evidence through injected adapters."""

import asyncio
import math

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.fact_check_evidence import decode_fact_check_candidates
from rasid_ai.fact_check_lookup import lookup_fact_check
from rasid_ai.fact_research_rag import RagClaimResult
from rasid_ai.pii_gate import scrub_text
from rasid_ai.retrieval_evidence import SelectedEvidence
from rasid_ai.sources import build_sources


async def research_fact_check_claim(
    claim, *, contract, scrubber, client, decode_reply,
    select_candidates, source_is_approved, evidence_scrubber,
    timeout_seconds, max_response_chars, max_candidates,
):
    """Perform one lookup; use no provider-specific wire format or defaults.

    Injected decoder, selection and approval are trusted local application
    code. Their correctness and real provenance require separate evidence.
    retrieval_index in SelectedEvidence is this lookup's candidate position,
    not a Qdrant point ID.
    """
    if (
        type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds) or timeout_seconds <= 0
        or type(max_response_chars) is not int or max_response_chars <= 0
        or type(max_candidates) is not int or max_candidates <= 0
        or not callable(decode_reply)
        or not callable(select_candidates)
        or not callable(source_is_approved)
    ):
        raise ServiceError("internal_error")
    if not callable(evidence_scrubber):
        raise ServiceError("pii_scrub_failed")

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds

    def check_deadline():
        if loop.time() >= deadline:
            raise ServiceError("ai_timeout")

    reply = await lookup_fact_check(
        claim, scrubber=scrubber, client=client,
        timeout_seconds=timeout_seconds,
        max_response_chars=max_response_chars,
    )
    check_deadline()
    candidates = decode_fact_check_candidates(
        reply, decode_reply=decode_reply, contract=contract,
        max_candidates=max_candidates,
    )
    check_deadline()

    failed = False
    selected = None
    try:
        indices = select_candidates(candidates)
        if type(indices) is not list or any(
            type(i) is not int or not 0 <= i < len(candidates)
            for i in indices
        ):
            raise ValueError("Invalid candidate selection.")
        selected = tuple(dict.fromkeys(indices))
        for index in selected:
            if source_is_approved(candidates[index]) is not True:
                raise ValueError("Unapproved source.")
    except (InvalidModelOutput, ServiceError):
        raise
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    check_deadline()

    descriptors = [{
        "type": "FactCheck",
        "title": candidates[i].title,
        "url": candidates[i].url,
    } for i in selected]
    sources = build_sources(
        contract, descriptors, list(range(len(descriptors)))
    )

    def key(source):
        return (source["type"], source["url"] or source["title"])

    retained = {key(source): i for i, source in enumerate(sources)}
    evidence = []
    trimmed = False
    for index, descriptor in zip(selected, descriptors):
        source_index = retained.get(key(descriptor))
        if source_index is None:
            trimmed = True
            continue
        check_deadline()
        cleaned = scrub_text(candidates[index].text, evidence_scrubber)
        check_deadline()
        evidence.append(SelectedEvidence(index, source_index, cleaned))

    check_deadline()
    return RagClaimResult(sources, tuple(evidence), trimmed)
