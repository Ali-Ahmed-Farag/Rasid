"""Execute the text pipeline with request-local resources."""

import asyncio

from rasid_ai.analysis_bridge import extract_pipeline_response
from rasid_ai.errors import ServiceError
from rasid_ai.text_pipeline import run_text_pipeline
from rasid_ai.token_budget import (
    ScanTokenBudget,
    TokenBudgetExceeded,
)


TEXT_TIMEOUT_SECONDS = 20


async def execute_text_analysis(
    content,
    *,
    contract,
    message_agent,
    link_agent,
    research_agent,
    writer_agent,
    token_limit,
    scrubber=None,
):
    """Execute explicitly configured text analysis adapters."""
    budget = ScanTokenBudget(token_limit)

    try:
        async with asyncio.timeout(TEXT_TIMEOUT_SECONDS):
            result = await run_text_pipeline(
                content,
                contract=contract,
                message_agent=message_agent,
                link_agent=link_agent,
                research_agent=research_agent,
                writer_agent=writer_agent,
                budget=budget,
                timeout_seconds=TEXT_TIMEOUT_SECONDS,
                scrubber=scrubber,
            )

            return extract_pipeline_response(
                result,
                contract=contract,
                input_type="text",
            )

    except TimeoutError:
        raise ServiceError("ai_timeout") from None
    except TokenBudgetExceeded:
        raise ServiceError("internal_error") from None
