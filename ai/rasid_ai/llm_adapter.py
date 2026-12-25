"""Call an injected LLM client only after scrubbing and token reservation."""

import asyncio
import math
from time import perf_counter
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.component_context import current_component_counters
from rasid_ai.pii_gate import scrub_text
from rasid_ai.retry_after import clean_retry_after
from rasid_ai.token_budget import ScanTokenBudget, TokenAccountingError


class ProviderUnavailable(Exception):
    """Represent a provider connection or server failure."""


class ProviderRateLimited(Exception):
    """Represent throttling without exposing raw provider headers."""

    def __init__(self, retry_after: str | None = None):
        self.retry_after = clean_retry_after(retry_after)
        super().__init__("Provider rate limited.")


class RateLimitedServiceError(ServiceError):
    """Carry only validated retry guidance in the established error envelope."""

    def __init__(self, retry_after: str | None = None):
        super().__init__("rate_limited")
        self.retry_after = clean_retry_after(retry_after)


@dataclass(frozen=True, repr=False)
class ProviderReply:
    """Carry provider text and measured input/output usage internally."""

    text: str
    input_tokens: int
    output_tokens: int

    def __repr__(self):
        return "<ProviderReply content redacted>"


class LlmClient(Protocol):
    """Internal client boundary without identity or arbitrary request fields."""

    async def complete(
        self, *, text: str, max_output_tokens: int
    ) -> ProviderReply:
        """Use provider/model/credentials configured by the concrete adapter."""
        ...


async def generate_text(
    content: str,
    *,
    scrubber: Callable[[str], str] | None,
    client: LlmClient,
    budget: ScanTokenBudget,
    count_input_tokens: Callable[[str], int],
    max_output_tokens: int,
    timeout_seconds: float,
) -> str:
    """Perform one gated attempt; no provider selection or retries yet.

    The token counter must include all input added by the concrete client,
    including wrappers/system instructions. Real-provider accuracy remains
    unverified until that adapter and tokenizer are selected.
    """
    if (
        type(max_output_tokens) is not int or max_output_tokens <= 0
        or type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds) or timeout_seconds <= 0
    ):
        raise ServiceError("internal_error")

    deadline = asyncio.get_running_loop().time() + timeout_seconds
    cleaned = scrub_text(content, scrubber)
    failed = False
    try:
        input_tokens = count_input_tokens(cleaned)
        if type(input_tokens) is not int or input_tokens < 0:
            raise ValueError("Invalid token count.")
    except Exception:
        failed = True
    if failed:
        raise ServiceError("internal_error") from None

    remaining = deadline - asyncio.get_running_loop().time()
    if remaining <= 0:
        raise ServiceError("ai_timeout")

    # Exhaustion stays an internal signal pending OQ-30.
    ticket = budget.reserve(input_tokens + max_output_tokens)
    usage = None
    error_code = None
    retry_after = None
    invalid_output = False
    reply = None
    counters = current_component_counters()
    started = perf_counter()
    completed = False

    try:
        reply = await asyncio.wait_for(
            client.complete(
                text=cleaned, max_output_tokens=max_output_tokens
            ),
            timeout=remaining,
        )
        if not isinstance(reply, ProviderReply):
            raise InvalidModelOutput()

        for count in (reply.input_tokens, reply.output_tokens):
            if type(count) is not int or count < 0:
                raise InvalidModelOutput()
        usage = reply.input_tokens + reply.output_tokens

        if (
            not isinstance(reply.text, str) or not reply.text.strip()
            or reply.output_tokens > max_output_tokens
        ):
            raise InvalidModelOutput()
        completed = True
    except asyncio.CancelledError:
        raise
    except TimeoutError:
        error_code = "ai_timeout"
    except ProviderRateLimited as error:
        error_code = "rate_limited"
        retry_after = error.retry_after
    except (ProviderUnavailable, OSError):
        error_code = "ai_unavailable"
    except InvalidModelOutput:
        error_code = "internal_error"
        invalid_output = True
    except Exception:
        error_code = "internal_error"
    finally:
        try:
            budget.settle(ticket, used_tokens=usage)
        except TokenAccountingError:
            # Accounting errors fail closed without inventing a new error code.
            error_code = "internal_error"
        finally:
            if counters is not None:
                counters.record_provider(
                    completed and error_code is None,
                    (perf_counter() - started) * 1000,
                )

    if invalid_output and error_code == "internal_error":
        raise InvalidModelOutput() from None
    if error_code == "rate_limited":
        raise RateLimitedServiceError(retry_after) from None
    if error_code is not None:
        raise ServiceError(error_code) from None
    return reply.text
