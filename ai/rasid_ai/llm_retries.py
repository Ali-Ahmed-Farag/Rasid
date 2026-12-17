"""Bound provider retries by one shared deadline and scan token budget."""

import asyncio
import math
from collections.abc import Callable

from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import LlmClient, generate_text
from rasid_ai.token_budget import ScanTokenBudget


async def generate_with_retries(
    content: str,
    *,
    scrubber: Callable[[str], str] | None,
    client: LlmClient,
    budget: ScanTokenBudget,
    count_input_tokens: Callable[[str], int],
    max_output_tokens: int,
    timeout_seconds: float,
    max_retries: int,
    retryable_codes: frozenset[str],
) -> str:
    """Retry only explicitly permitted failures, at most once.

    No production retry policy is selected here. Rate-limited retries are
    unsupported until Retry-After handling is integrated. The same scan
    budget is charged for every attempt, including unknown prior usage.
    """
    if (
        type(max_retries) is not int or max_retries not in (0, 1)
        or type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds) or timeout_seconds <= 0
        or not isinstance(retryable_codes, frozenset)
        or not retryable_codes.issubset({"ai_unavailable", "ai_timeout"})
    ):
        raise ServiceError("internal_error")

    timed_out = False
    try:
        async with asyncio.timeout(timeout_seconds):
            deadline = asyncio.get_running_loop().time() + timeout_seconds
            for attempt in range(max_retries + 1):
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    raise TimeoutError()

                try:
                    return await generate_text(
                        content,
                        scrubber=scrubber,
                        client=client,
                        budget=budget,
                        count_input_tokens=count_input_tokens,
                        max_output_tokens=max_output_tokens,
                        timeout_seconds=remaining,
                    )
                except ServiceError as error:
                    if (
                        attempt >= max_retries
                        or error.code not in retryable_codes
                    ):
                        raise
    except TimeoutError:
        timed_out = True

    if timed_out:
        raise ServiceError("ai_timeout") from None
    raise ServiceError("internal_error")
