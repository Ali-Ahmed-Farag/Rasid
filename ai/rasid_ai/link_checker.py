"""Check bounded links using H-05 and minimized threat-feed lookups."""

import asyncio
import math
from dataclasses import dataclass, field, replace
from typing import Literal
from urllib.parse import urlsplit

from rasid_ai.errors import ServiceError
from rasid_ai.unicode_privacy import reject_invisible_marks
from rasid_ai.fetch_addresses import (
    FetchPolicyError, FetchTransportError, FetchTimeoutError,
    FetchDestinationBlocked, FetchURLRejected, FetchResponseRejected,
)
from rasid_ai.link_selection import select_links
from rasid_ai.response_contract import ResponseContract
from rasid_ai.safe_fetcher import FetchPolicy, fetch_url
from rasid_ai.sources import build_sources
from rasid_ai.threat_feed import ThreatFeedClient, lookup_threat_sources


@dataclass(frozen=True, repr=False)
class LinkFailure:
    """Internal selected-position metadata, without URL or exception content."""

    position: int | None
    stage: Literal["fetch", "feed", "agent"]
    error_code: str | None = None
    policy_rejected: bool = False
    rejection_kind: Literal["destination", "url", "response", "policy"] | None = None

    def __repr__(self):
        return "<LinkFailure content redacted>"


@dataclass(frozen=True, repr=False)
class LinkAnalysis:
    """Internal agent result, not a public verdict or response envelope."""

    status: Literal["Succeeded", "Failed", "Skipped"]
    sources: list[dict]
    structural: list[dict]
    error_code: str | None = None
    unsafe_blocked: bool = False
    failures: list[LinkFailure] = field(default_factory=list)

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
    """Isolate optional per-link failures inside one bounded selected-link loop.

    unsafe_link_status remains explicit and retains its existing policy-only
    summary semantics. It does not declare a production verdict or safety label.
    """
    sources = []
    structural = []
    failures = []
    error_code = None
    position = None
    unsafe_blocked = False

    def record(stage, code=None, *, policy=False, rejection=None):
        nonlocal error_code, unsafe_blocked
        failures.append(LinkFailure(position, stage, code, policy, rejection))
        unsafe_blocked = unsafe_blocked or rejection == "destination"
        if error_code is None and code is not None:
            error_code = code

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

        if input_url is not None:
            reject_invisible_marks(input_url)

        for extracted_url in extracted_links:
            reject_invisible_marks(extracted_url)

        selected = select_links(
            input_url=input_url, extracted_links=extracted_links
        )
        if not selected:
            return LinkAnalysis("Skipped", [], [])

        async with asyncio.timeout(timeout_seconds):
            deadline = asyncio.get_running_loop().time() + timeout_seconds

            for position, url in enumerate(selected):
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    raise TimeoutError()

                try:
                    response = await fetch_url(
                        url,
                        policy=replace(
                            fetch_policy,
                            total_timeout_seconds=min(
                                remaining,
                                fetch_policy.total_timeout_seconds,
                            ),
                        ),
                    )
                except FetchTimeoutError:
                    record("fetch", "ai_timeout")
                    continue
                except FetchTransportError:
                    record("fetch", "ai_unavailable")
                    continue
                except FetchDestinationBlocked:
                    record("fetch", policy=True, rejection="destination")
                    continue
                except FetchResponseRejected:
                    record("fetch", policy=True, rejection="response")
                    continue
                except FetchURLRejected:
                    record("fetch", policy=True, rejection="url")
                    continue
                except FetchPolicyError:
                    record("fetch", policy=True, rejection="policy")
                    continue

                parsed = urlsplit(url)
                structural.append({
                    "scheme": parsed.scheme,
                    "host": parsed.hostname,
                    "http_status": response.status,
                    "redirect_count": response.redirect_count,
                })
                del response

                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    raise TimeoutError()

                try:
                    retrieved = await lookup_threat_sources(
                        url,
                        client=feed_client,
                        contract=contract,
                        timeout_seconds=min(
                            remaining, feed_timeout_seconds
                        ),
                    )
                    combined = sources + retrieved
                    sources = build_sources(
                        contract, combined, list(range(len(combined)))
                    )
                except ServiceError as error:
                    if error.code in ("rate_limited", "pii_scrub_failed"):
                        raise
                    record("feed", error.code)
                    continue

            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError()

        if not failures:
            status = "Succeeded"
        elif all(item.rejection_kind == "destination" for item in failures):
            status = unsafe_link_status
        else:
            status = "Failed"

        return LinkAnalysis(
            status, sources, structural,
            error_code, unsafe_blocked, failures,
        )

    except asyncio.CancelledError:
        raise
    except TimeoutError:
        record("agent", "ai_timeout")
        error_code = "ai_timeout"
    except ServiceError as error:
        if error.code in ("rate_limited", "pii_scrub_failed"):
            raise
        record("agent", error.code)
        error_code = error.code
    except Exception:
        record("agent", "internal_error")
        error_code = "internal_error"

    return LinkAnalysis(
        "Failed", sources, structural,
        error_code, unsafe_blocked, failures,
    )
