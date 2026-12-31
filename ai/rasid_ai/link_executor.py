"""Execute URL-only analysis with request-local resources."""

import asyncio

from rasid_ai.analysis_bridge import extract_pipeline_response
from rasid_ai.errors import ServiceError
from rasid_ai.pii_gate import (
    is_trusted_shared_scrubber,
    scrub_text,
)
from rasid_ai.link_pipeline import run_link_pipeline
from rasid_ai.token_budget import (
    ScanTokenBudget,
    TokenBudgetExceeded,
)


LINK_TIMEOUT_SECONDS = 20


async def execute_link_analysis(
    input_url,
    *,
    contract,
    link_agent,
    writer_agent,
    token_limit,
    scrubber=None,
):
    """Execute explicitly configured link analysis adapters."""
    budget = ScanTokenBudget(token_limit)

    try:
        async with asyncio.timeout(LINK_TIMEOUT_SECONDS):
            if scrubber is not None:
                if not is_trusted_shared_scrubber(scrubber):
                    raise ServiceError("pii_scrub_failed")

                cleaned_url = scrub_text(input_url, scrubber)

                # Redacted URLs must not become new destinations.
                if cleaned_url != input_url:
                    raise ServiceError("pii_scrub_failed")

            result = await run_link_pipeline(
                input_url,
                contract=contract,
                link_agent=link_agent,
                writer_agent=writer_agent,
                budget=budget,
                timeout_seconds=LINK_TIMEOUT_SECONDS,
            )

            return extract_pipeline_response(
                result,
                contract=contract,
                input_type="link",
            )

    except TimeoutError:
        raise ServiceError("ai_timeout") from None
    except TokenBudgetExceeded:
        raise ServiceError("internal_error") from None
