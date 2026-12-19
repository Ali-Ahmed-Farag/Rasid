"""Apply H-05 checks to every fetch and manual redirect."""

import asyncio
import math
from dataclasses import dataclass, replace
from urllib.parse import urljoin

from rasid_ai.fetch_addresses import (
    FetchPolicyError, FetchURLRejected, FetchResponseRejected,
    FetchTransportError, FetchTimeoutError,
    validate_addresses,
)
from rasid_ai.fetch_connection import open_pinned_connection
from rasid_ai.fetch_dns import resolve_target
from rasid_ai.fetch_http import (
    REDIRECT_STATUSES,
    FetchResponse,
    exchange_http,
)
from rasid_ai.fetch_url import parse_fetch_url


@dataclass(frozen=True)
class FetchPolicy:
    """Require explicit limits without declaring production defaults."""

    allowed_ports: frozenset[int]
    allowed_media_types: frozenset[str]
    dns_timeout_seconds: float
    connect_timeout_seconds: float
    exchange_timeout_seconds: float
    total_timeout_seconds: float
    max_header_bytes: int
    max_body_bytes: int

    def __post_init__(self):
        if (
            not isinstance(self.allowed_ports, frozenset)
            or not self.allowed_ports
            or any(type(port) is not int or not 1 <= port <= 65535
                   for port in self.allowed_ports)
            or not isinstance(self.allowed_media_types, frozenset)
            or not self.allowed_media_types
            or any(
                not isinstance(media, str)
                or media != media.lower()
                or media.count("/") != 1
                or "*" in media
                or any(char.isspace() for char in media)
                for media in self.allowed_media_types
            )
        ):
            raise FetchPolicyError()

        for value in (
            self.dns_timeout_seconds,
            self.connect_timeout_seconds,
            self.exchange_timeout_seconds,
            self.total_timeout_seconds,
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value <= 0
            ):
                raise FetchPolicyError()

        for value in (self.max_header_bytes, self.max_body_bytes):
            if type(value) is not int or value <= 0:
                raise FetchPolicyError()


async def fetch_url(value: str, *, policy: FetchPolicy) -> FetchResponse:
    """Fetch without proxies, automatic redirects, cookies or credentials.

    All resolver answers must be public. This baseline connects to the first
    approved answer and does not retry a failed connection.
    Returned body bytes remain untrusted and require H-01 before external AI.
    """
    if not isinstance(policy, FetchPolicy):
        raise FetchPolicyError()

    try:
        async with asyncio.timeout(policy.total_timeout_seconds):
            current = value
            for redirects_followed in range(4):
                try:
                    target = parse_fetch_url(
                        current, allowed_ports=policy.allowed_ports
                    )
                except FetchURLRejected:
                    if redirects_followed:
                        raise FetchResponseRejected() from None
                    raise
                addresses = validate_addresses(
                    await resolve_target(
                        target, timeout_seconds=policy.dns_timeout_seconds
                    )
                )
                reader, writer = await open_pinned_connection(
                    target, addresses[0],
                    timeout_seconds=policy.connect_timeout_seconds,
                )
                response = await exchange_http(
                    reader, writer, target,
                    max_header_bytes=policy.max_header_bytes,
                    max_body_bytes=policy.max_body_bytes,
                    timeout_seconds=policy.exchange_timeout_seconds,
                    allowed_media_types=policy.allowed_media_types,
                )

                if response.status not in REDIRECT_STATUSES:
                    return replace(
                        response, redirect_count=redirects_followed
                    )

                if redirects_followed == 3:
                    raise FetchResponseRejected()

                locations = [
                    location for name, location in response.headers
                    if name == b"location"
                ]
                if len(locations) != 1 or not locations[0]:
                    raise FetchResponseRejected()

                try:
                    location = locations[0].decode("ascii")
                except UnicodeDecodeError:
                    raise FetchResponseRejected() from None
                # Validate the raw Location before urljoin can strip whitespace.
                if any(
                    char.isspace() or ord(char) < 32 or ord(char) == 127
                    for char in location
                ) or "\\" in location:
                    raise FetchResponseRejected()

                current = urljoin(current, location)

    except asyncio.CancelledError:
        raise
    except FetchPolicyError:
        raise
    except TimeoutError:
        raise FetchTimeoutError() from None
    except Exception:
        raise FetchTransportError() from None

    raise FetchResponseRejected()
