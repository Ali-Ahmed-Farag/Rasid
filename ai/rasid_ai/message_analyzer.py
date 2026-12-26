"""Run message extraction with local phone handling and isolated failures."""

import asyncio
import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.llm_adapter import LlmClient
from rasid_ai.llm_retries import generate_with_retries
from rasid_ai.message_output import parse_message_output
from rasid_ai.message_links import extract_message_links, redact_message_links
from rasid_ai.message_prompt import (
    MessagePromptClient, render_message_prompt,
)
from rasid_ai.pii_gate import (
    scrub_text,
    is_trusted_shared_scrubber,
    SharedPiiTransform,
)
from rasid_ai.token_budget import ScanTokenBudget, TokenBudgetExceeded


@dataclass(frozen=True, repr=False)
class MessageAnalysis:
    """Internal agent result; not a new public API envelope."""

    status: Literal["Succeeded", "Failed"]
    extracted: dict
    error_code: str | None = None

    def __repr__(self):
        return "<MessageAnalysis content redacted>"


def _extract_local_phones(content, extractor):
    failed = extractor is None
    phones = None
    if not failed:
        try:
            phones = extractor(content)
            if type(phones) is not list or any(
                not isinstance(phone, str) or not phone.strip()
                or phone not in content for phone in phones
            ):
                failed = True
        except Exception:
            failed = True

    if failed:
        raise ServiceError("pii_scrub_failed") from None
    return list(phones)


async def analyze_message(
    content: str,
    *,
    phone_extractor: Callable[[str], list[str]] | None,
    scrubber: Callable[[str], str] | None,
    client: LlmClient,
    prompt: str,
    budget: ScanTokenBudget,
    count_input_tokens: Callable[[str], int],
    max_output_tokens: int,
    timeout_seconds: float,
    max_retries: int,
    retryable_codes: frozenset[str],
) -> MessageAnalysis:
    """Extract only from scrubbed text, without fetching pages or logging.

    The real phone extractor and scrubber must use DE rules. A literal check
    against locally extracted phones is an extra safeguard, not a complete
    PII detector or proof of normalization parity.
    """
    phones = []
    links = []
    error_code = None
    try:
        if (
            not isinstance(content, str) or not content.strip()
            or type(timeout_seconds) not in (int, float)
            or not math.isfinite(timeout_seconds) or timeout_seconds <= 0
        ):
            raise ServiceError("internal_error")

        deadline = asyncio.get_running_loop().time() + timeout_seconds
        phones = _extract_local_phones(content, phone_extractor)
        links = extract_message_links(content)
        cleaned_input = None

        def transform(cleaned):
            nonlocal cleaned_input
            if any(phone in cleaned for phone in phones):
                raise ServiceError("pii_scrub_failed")
            cleaned_input = redact_message_links(cleaned)
            return cleaned_input

        def checked_scrub(text):
            return transform(scrub_text(text, scrubber))

        if is_trusted_shared_scrubber(scrubber):
            checked_scrub = SharedPiiTransform(
                scrubber, transform
            )

        def count_prompt_tokens(cleaned):
            return count_input_tokens(render_message_prompt(prompt, cleaned))

        wrapped_client = MessagePromptClient(client, prompt)
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining <= 0:
            raise ServiceError("ai_timeout")

        raw_output = await generate_with_retries(
            content,
            scrubber=checked_scrub,
            client=wrapped_client,
            budget=budget,
            count_input_tokens=count_prompt_tokens,
            max_output_tokens=max_output_tokens,
            timeout_seconds=remaining,
            max_retries=max_retries,
            retryable_codes=retryable_codes,
        )
        extracted = parse_message_output(
            raw_output, cleaned_text=cleaned_input
        )
        extracted["links"] = list(links)
        extracted["phones"] = phones[:5]
        return MessageAnalysis("Succeeded", extracted)

    except asyncio.CancelledError:
        raise
    except TokenBudgetExceeded:
        # Do not select public exhaustion behavior while OQ-30 is pending.
        raise
    except ServiceError as error:
        if isinstance(error, InvalidModelOutput) or error.code in (
            "pii_scrub_failed", "rate_limited"
        ):
            raise
        error_code = error.code
    except Exception:
        error_code = "internal_error"

    return MessageAnalysis(
        "Failed",
        {"claims": [], "links": list(links), "entities": [], "phones": phones[:5]},
        error_code=error_code,
    )
