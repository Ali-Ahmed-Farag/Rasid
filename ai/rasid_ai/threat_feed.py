"""Look up minimized URL indicators through an injected feed client."""

import asyncio
import copy
import math
from collections import deque
from typing import Protocol

from rasid_ai.errors import ServiceError
from rasid_ai.unicode_privacy import reject_invisible_marks
from rasid_ai.link_selection import normalize_feed_url
from rasid_ai.llm_adapter import (
    ProviderRateLimited, ProviderUnavailable, RateLimitedServiceError,
)
from rasid_ai.response_contract import ResponseContract
from rasid_ai.sources import build_sources


class ThreatFeedClient(Protocol):
    """Internal boundary, not the pending provider API/response contract."""

    async def lookup(self, *, url_indicator: str) -> list[dict]:
        """Return retrieved public-source descriptors supporting the lookup."""
        ...


class StubThreatFeedClient:
    """Consume fictional scripted results without network access or URL storage."""

    def __init__(self, steps: list[list[dict] | Exception]):
        if type(steps) is not list or any(
            not isinstance(step, (list, Exception)) for step in steps
        ):
            raise ValueError("Invalid offline feed script.")
        self._steps = deque(copy.deepcopy(steps))
        self.call_count = 0

    def __repr__(self):
        return "<StubThreatFeedClient offline>"

    async def lookup(self, *, url_indicator: str) -> list[dict]:
        self.call_count += 1
        if not self._steps:
            raise ProviderUnavailable()
        step = self._steps.popleft()
        if isinstance(step, Exception):
            raise step
        return step


async def lookup_threat_sources(
    url: str,
    *,
    client: ThreatFeedClient | None,
    contract: ResponseContract,
    timeout_seconds: float,
) -> list[dict]:
    """Return validated ThreatFeed source descriptors, never a safety verdict.

    The concrete adapter must establish genuine retrieval and public source-page
    provenance. Structural validation cannot prove either. The checked target
    must not be echoed as a public evidence URL.
    """
    if (
        type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds) or timeout_seconds <= 0
    ):
        raise ServiceError("internal_error")
    if client is None:
        raise ServiceError("ai_unavailable")

    reject_invisible_marks(url)
    indicator = normalize_feed_url(url)
    error_code = None
    retry_after = None
    result = None
    try:
        candidates = await asyncio.wait_for(
            client.lookup(url_indicator=indicator),
            timeout=timeout_seconds,
        )
        if type(candidates) is not list:
            raise ValueError("Invalid feed response.")

        for candidate in candidates:
            if type(candidate) is not dict or candidate.get("type") != "ThreatFeed":
                raise ValueError("Invalid feed source type.")
            source = contract.validate_source(candidate)
            if normalize_feed_url(source["url"]) == indicator:
                raise ValueError("Checked target is not an evidence source page.")

        result = build_sources(
            contract, candidates, list(range(len(candidates)))
        )
    except asyncio.CancelledError:
        raise
    except TimeoutError:
        error_code = "ai_timeout"
    except ProviderRateLimited as error:
        error_code = "rate_limited"
        retry_after = error.retry_after
    except (ProviderUnavailable, OSError):
        error_code = "ai_unavailable"
    except Exception:
        error_code = "internal_error"

    if error_code == "rate_limited":
        raise RateLimitedServiceError(retry_after) from None
    if error_code is not None:
        raise ServiceError(error_code) from None
    return result
