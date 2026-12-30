"""Execute the offline verdict writer through existing gated components."""

import asyncio
import math

from rasid_ai.errors import ServiceError
from rasid_ai.message_links import redact_message_links
from rasid_ai.pii_gate import (
    is_trusted_shared_scrubber,
    SharedPiiTransform,
)
from rasid_ai.response_contract import BilingualDraftResponseContract
from rasid_ai.llm_retries import generate_with_retries
from rasid_ai.writer_evidence import (
    prepare_writer_evidence,
    parse_bound_verdict,
    parse_bound_bilingual_verdict,
)
from rasid_ai.writer_prompt import (
    WriterPromptClient,
    load_bilingual_writer_prompt,
)
from rasid_ai.writer_privacy import (
    clean_writer_input,
    validate_writer_output,
)


async def generate_verdict(content, **options):
    """Generate a draft using the existing single-language path."""
    return await _generate_verdict(
        content, bilingual=False, **options
    )


async def generate_bilingual_verdict(
    content, *, prompt_path, contract, **options
):
    """Generate an explicit inactive bilingual draft."""
    if type(contract) is not BilingualDraftResponseContract:
        raise ServiceError("internal_error")

    prompt = load_bilingual_writer_prompt(prompt_path)

    return await _generate_verdict(
        content,
        bilingual=True,
        contract=contract,
        prompt=prompt,
        **options,
    )


async def _generate_verdict(
    content,
    *,
    bilingual,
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
    if not bilingual and isinstance(
        contract, BilingualDraftResponseContract
    ):
        raise ServiceError("internal_error")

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

    if is_trusted_shared_scrubber(scrubber):
        checked_scrub = SharedPiiTransform(
            scrubber, redact_message_links
        )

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

    parser = (
        parse_bound_bilingual_verdict
        if bilingual else parse_bound_verdict
    )
    bound = parser(raw, snapshot)
    validate_writer_output(bound, scrubber)

    if asyncio.get_running_loop().time() >= deadline:
        raise ServiceError("ai_timeout")

    return snapshot, bound


async def write_verdict(content, **options):
    """Generate and assemble the existing single-language verdict."""
    return await _write_verdict(
        content, generator=generate_verdict, **options
    )


async def write_bilingual_verdict(content, **options):
    """Generate and assemble an inactive bilingual draft response."""
    return await _write_verdict(
        content, generator=generate_bilingual_verdict, **options
    )


async def _write_verdict(
    content,
    *,
    generator,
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

    from rasid_ai.writer_assembly import (
        assemble_skipped_writer_response,
    )

    research = generation_options.get("research")
    contract = generation_options["contract"]
    bilingual = generator is generate_bilingual_verdict

    if bilingual != isinstance(
        contract, BilingualDraftResponseContract
    ):
        raise ServiceError("internal_error")

    if (
        not isinstance(content, str)
        or not callable(generation_options.get("scrubber"))
    ):
        raise ServiceError("pii_scrub_failed")

    if getattr(research, "evidence", None) == ():
        # Validate the research bundle before local abstention.
        # Invalid input must never become a successful verdict.
        prepare_writer_evidence(
            contract,
            research,
            evidence_scrubber=generation_options["scrubber"],
            max_evidence=generation_options.get("max_evidence"),
        )

        result = assemble_skipped_writer_response(
            contract,
            fields,
            input_type=input_type,
            bilingual=bilingual,
        )

        if loop.time() >= deadline:
            raise ServiceError("ai_timeout")

        return result

    snapshot, bound = await generator(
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
