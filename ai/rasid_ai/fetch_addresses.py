"""Validate fetch destination addresses without opening connections."""

from collections.abc import Iterable
from ipaddress import IPv4Address, IPv6Address, ip_address


class FetchPolicyError(ValueError):
    """Reject a destination without exposing its address or URL."""

    def __init__(self):
        super().__init__("Fetch destination rejected.")


class FetchDestinationBlocked(FetchPolicyError):
    """Reject a forbidden destination or an unverified connected peer."""


class FetchURLRejected(FetchPolicyError):
    """Reject unsupported URL forms independently of destination safety."""


class FetchResponseRejected(FetchPolicyError):
    """Reject response format, content or limits without a safety verdict."""


class FetchTransportError(FetchPolicyError):
    """Represent a transport failure without labelling the target unsafe."""


class FetchTimeoutError(FetchTransportError):
    """Represent a bounded DNS, connection or HTTP wait timing out."""


def public_address(value: str) -> IPv4Address | IPv6Address:
    """Require a global unicast address without IPv6 scope identifiers."""
    if not isinstance(value, str):
        raise FetchPolicyError()
    if "%" in value:
        raise FetchDestinationBlocked()

    try:
        address = ip_address(value)
    except ValueError:
        raise FetchPolicyError() from None

    if (
        not address.is_global
        or address.is_multicast
        or address.is_unspecified
        or address.is_loopback
        or address.is_link_local
        or address.is_reserved
    ):
        raise FetchDestinationBlocked()

    if isinstance(address, IPv6Address):
        if address.ipv4_mapped is not None:
            public_address(str(address.ipv4_mapped))
        # Conservatively exclude transition mechanisms from direct fetching.
        if address.sixtofour is not None or address.teredo is not None:
            raise FetchDestinationBlocked()

    return address


def validate_addresses(values: Iterable[str]) -> tuple[str, ...]:
    """Validate every resolver answer before returning any destination."""
    if isinstance(values, (str, bytes)):
        raise FetchPolicyError()

    approved = []
    try:
        for value in values:
            address = str(public_address(value))
            if address not in approved:
                approved.append(address)
    except FetchPolicyError:
        raise
    except Exception:
        raise FetchPolicyError() from None

    if not approved:
        raise FetchPolicyError()

    return tuple(approved)
