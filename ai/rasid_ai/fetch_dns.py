"""Resolve and validate all destination answers before connecting."""

import asyncio
import math
import socket

from rasid_ai.fetch_addresses import (
    FetchPolicyError, FetchTransportError, FetchTimeoutError,
    validate_addresses,
)
from rasid_ai.fetch_url import FetchTarget


async def resolve_target(
    target: FetchTarget,
    *,
    timeout_seconds: float,
) -> tuple[str, ...]:
    """Bound the DNS wait and reject any nonpublic answer.

    The system resolver runs in the event loop executor. Timing out stops
    awaiting its result; it does not terminate an underlying resolver thread.
    Transport must connect numerically to a returned IP without resolving again.
    """
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
    ):
        raise FetchPolicyError()

    try:
        records = await asyncio.wait_for(
            asyncio.get_running_loop().getaddrinfo(
                target.host,
                target.port,
                family=socket.AF_UNSPEC,
                type=socket.SOCK_STREAM,
                proto=socket.IPPROTO_TCP,
            ),
            timeout=timeout_seconds,
        )

        addresses = []
        for family, kind, protocol, canonical_name, sockaddr in records:
            if family not in (socket.AF_INET, socket.AF_INET6):
                raise FetchPolicyError()
            if kind != socket.SOCK_STREAM or protocol != socket.IPPROTO_TCP:
                raise FetchPolicyError()
            addresses.append(sockaddr[0])

        return validate_addresses(addresses)
    except asyncio.CancelledError:
        raise
    except FetchPolicyError:
        raise
    except TimeoutError:
        raise FetchTimeoutError() from None
    except Exception:
        raise FetchTransportError() from None
