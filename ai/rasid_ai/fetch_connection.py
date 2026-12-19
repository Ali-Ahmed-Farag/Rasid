"""Connect to a numeric approved IP and verify the remote peer."""

import asyncio
import math
import socket
import ssl
from ipaddress import IPv6Address

from rasid_ai.fetch_addresses import (
    FetchPolicyError, FetchDestinationBlocked, FetchTransportError, FetchTimeoutError,
    public_address,
)
from rasid_ai.fetch_url import FetchTarget



def _create_socket(family: int) -> socket.socket:
    """Create a socket through a locally replaceable factory."""
    return socket.socket(family, socket.SOCK_STREAM)

def verify_peer(peer, approved_ip: str) -> None:
    """Require the connected peer to match the approved public address."""
    try:
        approved = public_address(approved_ip)
        actual = public_address(peer[0])
        if actual != approved:
            raise FetchDestinationBlocked()
    except Exception:
        raise FetchDestinationBlocked() from None


async def open_pinned_connection(
    target: FetchTarget,
    approved_ip: str,
    *,
    timeout_seconds: float,
) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """Connect without another hostname lookup or environment proxies."""
    address = public_address(approved_ip)
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
    ):
        raise FetchPolicyError()

    family = socket.AF_INET6 if isinstance(address, IPv6Address) else socket.AF_INET
    destination = (
        (str(address), target.port, 0, 0)
        if family == socket.AF_INET6 else (str(address), target.port)
    )
    raw_socket = None
    writer = None

    try:
        async with asyncio.timeout(timeout_seconds):
            raw_socket = _create_socket(family)
            raw_socket.setblocking(False)
            # A canonical numeric address prevents hostname DNS resolution.
            await asyncio.get_running_loop().sock_connect(
                raw_socket, destination
            )
            verify_peer(raw_socket.getpeername(), str(address))

            options = {}
            if target.scheme == "https":
                options = {
                    "ssl": ssl.create_default_context(),
                    "server_hostname": target.host,
                    "ssl_handshake_timeout": timeout_seconds,
                }

            reader, writer = await asyncio.open_connection(
                sock=raw_socket, **options
            )
            # Ownership transferred to the stream transport.
            raw_socket = None
            verify_peer(writer.get_extra_info("peername"), str(address))
            return reader, writer

    except asyncio.CancelledError:
        if writer is not None:
            writer.close()
        raise
    except FetchPolicyError:
        if writer is not None:
            writer.close()
        raise
    except TimeoutError:
        if writer is not None:
            writer.close()
        raise FetchTimeoutError() from None
    except Exception:
        if writer is not None:
            writer.close()
        raise FetchTransportError() from None
    finally:
        if raw_socket is not None:
            raw_socket.close()
