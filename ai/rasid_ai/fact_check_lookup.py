"""Scrub and bound a single Fact Check lookup without interpreting evidence."""

import asyncio
import math

from rasid_ai.errors import ServiceError
from rasid_ai.fact_check import FactCheckClient, FactCheckReply
from rasid_ai.pii_gate import scrub_text


async def lookup_fact_check(
    claim: str,
    *,
    scrubber,
    client: FactCheckClient,
    timeout_seconds: float,
    max_response_chars: int,
) -> FactCheckReply:
    """Perform one attempt using only a scrubbed claim.

    Limits are caller supplied, not approved production defaults.
    The reply remains untrusted and must not become a source directly.
    """
    if (
        not isinstance(claim, str) or not claim.strip()
        or type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds) or timeout_seconds <= 0
        or type(max_response_chars) is not int or max_response_chars <= 0
    ):
        raise ServiceError("internal_error")

    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout_seconds
    cleaned = scrub_text(claim, scrubber)
    remaining = deadline - loop.time()
    if remaining <= 0:
        raise ServiceError("ai_timeout")
    if not cleaned.strip():
        raise ServiceError("pii_scrub_failed")

    error_code = None
    try:
        async with asyncio.timeout(remaining):
            reply = await client.lookup_claim(claim=cleaned)
        if loop.time() >= deadline:
            raise TimeoutError()
        if (
            type(reply) is not FactCheckReply
            or not isinstance(reply.text, str)
            or len(reply.text) > max_response_chars
        ):
            error_code = "internal_error"
        else:
            return reply
    except asyncio.CancelledError:
        raise
    except ServiceError:
        raise
    except TimeoutError:
        error_code = "ai_timeout"
    except Exception:
        error_code = "ai_unavailable"

    raise ServiceError(error_code) from None
