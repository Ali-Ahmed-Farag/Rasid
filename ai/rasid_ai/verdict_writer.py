"""Execute the offline verdict writer through existing gated components."""

import asyncio
import math

from rasid_ai.errors import ServiceError
from rasid_ai.llm_retries import generate_with_retries
from rasid_ai.writer_evidence import (
    prepare_writer_evidence,
    parse_bound_verdict,
)
from rasid_ai.writer_prompt import WriterPromptClient
from rasid_ai.writer_privacy import (
    clean_writer_input,
    validate_writer_output,
)


async def generate_verdict(
    content,
    *,
    contract,
    research,
    scrubber,
    client,
    prompt,
    budget,
    count_input_tokens,
    max_evidence,
    max_output_tokens,
    timeout_seconds,
    max_retries,
    retryable_codes,
):
    """Return a request-bound draft, not an approved final verdict."""
    if (
        not isinstance(content, str)
        or not callable(scrubber)
    ):
        raise ServiceError("pii_scrub_failed")

    if (
        type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
    ):
        raise ServiceError("internal_error")

    deadline = asyncio.get_running_loop().time() + timeout_seconds

    def checked_scrub(text):
        return clean_writer_input(text, scrubber)

    snapshot = prepare_writer_evidence(
        contract,
        research,
        evidence_scrubber=checked_scrub,
        max_evidence=max_evidence,
    )

    wrapped = WriterPromptClient(client, prompt, snapshot)

    def count_rendered_tokens(cleaned_text):
        return count_input_tokens(wrapped.render(cleaned_text))

    remaining = deadline - asyncio.get_running_loop().time()
    if remaining <= 0:
        raise ServiceError("ai_timeout")

    raw = await generate_with_retries(
        content,
        scrubber=checked_scrub,
        client=wrapped,
        budget=budget,
        count_input_tokens=count_rendered_tokens,
        max_output_tokens=max_output_tokens,
        timeout_seconds=remaining,
        max_retries=max_retries,
        retryable_codes=retryable_codes,
    )

    bound = parse_bound_verdict(raw, snapshot)
    validate_writer_output(bound, scrubber)

    if asyncio.get_running_loop().time() >= deadline:
        raise ServiceError("ai_timeout")

    return snapshot, bound


async def write_verdict(
    content,
    *,
    fields,
    input_type,
    evidence_is_sufficient,
    reason_is_supported,
    user_reports_title=None,
    **generation_options,
):
    """Generate and assemble a verdict using explicit local policies."""
    from rasid_ai.writer_assembly import assemble_writer_response

    if (
        not callable(evidence_is_sufficient)
        or not callable(reason_is_supported)
    ):
        raise ServiceError("internal_error")

    timeout_seconds = generation_options.get("timeout_seconds")
    if (
        type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
    ):
        raise ServiceError("internal_error")

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds

    snapshot, bound = await generate_verdict(
        content,
        **generation_options,
    )

    if loop.time() >= deadline:
        raise ServiceError("ai_timeout")

    result = assemble_writer_response(
        generation_options["contract"],
        fields,
        input_type=input_type,
        snapshot=snapshot,
        bound=bound,
        evidence_is_sufficient=evidence_is_sufficient,
        reason_is_supported=reason_is_supported,
        user_reports_title=user_reports_title,
    )

    if loop.time() >= deadline:
        raise ServiceError("ai_timeout")

    return result
