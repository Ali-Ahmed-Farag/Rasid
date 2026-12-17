"""Check bounded links using H-05 and minimized threat-feed lookups."""

import asyncio
import math
from dataclasses import dataclass, replace
from typing import Literal
from urllib.parse import urlsplit

from rasid_ai.errors import ServiceError
from rasid_ai.fetch_addresses import (
    FetchPolicyError, FetchTransportError, FetchTimeoutError,
)
from rasid_ai.link_selection import select_links
from rasid_ai.response_contract import ResponseContract
from rasid_ai.safe_fetcher import FetchPolicy, fetch_url
from rasid_ai.sources import build_sources
from rasid_ai.threat_feed import ThreatFeedClient, lookup_threat_sources


@dataclass(frozen=True, repr=False)
class LinkAnalysis:
    """Internal agent result, not a public verdict or response envelope."""

    status: Literal["Succeeded", "Failed", "Skipped"]
    sources: list[dict]
    structural: list[dict]
    error_code: str | None = None
    unsafe_blocked: bool = False

    def __repr__(self):
        return "<LinkAnalysis content redacted>"


async def check_links(
    *,
    input_url: str | None,
    extracted_links: list[str],
    feed_client: ThreatFeedClient | None,
    contract: ResponseContract,
    fetch_policy: FetchPolicy,
    timeout_seconds: float,
    feed_timeout_seconds: float,
    unsafe_link_status: Literal["Failed", "Skipped"],
) -> LinkAnalysis:
    """Use structural metadata and feeds only; never call an LLM.

    unsafe_link_status is explicit because the shared unsafe-label decision
    remains pending. Tests using a value do not approve production semantics.
    """
    sources = []
    structural = []
    error_code = None

    try:
        if (
            unsafe_link_status not in ("Failed", "Skipped")
            or not isinstance(fetch_policy, FetchPolicy)
            or any(
                type(value) not in (int, float)
                or not math.isfinite(value) or value <= 0
                for value in (timeout_seconds, feed_timeout_seconds)
            )
        ):
            raise ServiceError("internal_error")

        selected = select_links(
            input_url=input_url, extracted_links=extracted_links
        )
        if not selected:
            return LinkAnalysis("Skipped", [], [])

        async with asyncio.timeout(timeout_seconds):
            deadline = asyncio.get_running_loop().time() + timeout_seconds
            for url in selected:
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    raise TimeoutError()

                response = await fetch_url(
                    url,
                    policy=replace(
                        fetch_policy,
                        total_timeout_seconds=min(
                            remaining, fetch_policy.total_timeout_seconds
                        ),
                    ),
                )
                parsed = urlsplit(url)
                structural.append({
                    "scheme": parsed.scheme,
                    "host": parsed.hostname,
                    "http_status": response.status,
                    "redirect_count": response.redirect_count,
                })
                # The response body is deliberately not consumed by analysis.
                del response

                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    raise TimeoutError()
                retrieved = await lookup_threat_sources(
                    url,
                    client=feed_client,
                    contract=contract,
                    timeout_seconds=min(remaining, feed_timeout_seconds),
                )
                combined = sources + retrieved
                sources = build_sources(
                    contract, combined, list(range(len(combined)))
                )

        return LinkAnalysis("Succeeded", sources, structural)

    except asyncio.CancelledError:
        raise
    except FetchTimeoutError:
        error_code = "ai_timeout"
    except FetchTransportError:
        error_code = "ai_unavailable"
    except FetchPolicyError:
        return LinkAnalysis(
            unsafe_link_status, sources, structural, unsafe_blocked=True
        )
    except TimeoutError:
        error_code = "ai_timeout"
    except ServiceError as error:
        if error.code in ("rate_limited", "pii_scrub_failed"):
            raise
        error_code = error.code
    except Exception:
        error_code = "internal_error"

    return LinkAnalysis("Failed", sources, structural, error_code=error_code)
