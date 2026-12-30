"""Execute image analysis with a shared request deadline."""

import asyncio

from rasid_ai.analysis_bridge import extract_pipeline_response
from rasid_ai.errors import ServiceError
from rasid_ai.image_pipeline import run_image_pipeline
from rasid_ai.token_budget import (
    ScanTokenBudget,
    TokenBudgetExceeded,
)


IMAGE_TIMEOUT_SECONDS = 70


async def execute_image_analysis(
    image,
    *,
    contract,
    ocr,
    analyze_text,
    token_limit,
    scrubber=None,
):
    """Run trusted OCR and analysis adapters with one token budget."""
    budget = ScanTokenBudget(token_limit)

    try:
        async with asyncio.timeout(IMAGE_TIMEOUT_SECONDS):
            result = await run_image_pipeline(
                image,
                ocr=ocr,
                analyze_text=analyze_text,
                contract=contract,
                budget=budget,
                timeout_seconds=IMAGE_TIMEOUT_SECONDS,
                scrubber=scrubber,
            )

            if result.response is not None:
                return contract.validate(
                    result.response,
                    input_type="image",
                )

            if result.pipeline is None:
                raise ServiceError("internal_error")

            # Propagate failed writer outcomes without inventing a verdict.
            extract_pipeline_response(
                result.pipeline,
                contract=contract,
                input_type="text",
            )

            raise ServiceError("internal_error")

    except TimeoutError:
        raise ServiceError("ai_timeout") from None
    except TokenBudgetExceeded:
        raise ServiceError("internal_error") from None
