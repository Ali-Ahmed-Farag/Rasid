"""Parse fetch URLs before DNS resolution or network access."""

from dataclasses import dataclass
from ipaddress import ip_address
from urllib.parse import urlsplit

from rasid_ai.fetch_addresses import (
    FetchPolicyError, FetchURLRejected, FetchDestinationBlocked, public_address,
)


@dataclass(frozen=True, repr=False)
class FetchTarget:
    """Hold request components without exposing URLs through repr."""

    scheme: str
    host: str
    port: int
    request_target: str
    host_header: str

    def __repr__(self) -> str:
        return "<FetchTarget values redacted>"


def parse_fetch_url(
    value: str,
    *,
    allowed_ports: frozenset[int],
) -> FetchTarget:
    """Validate syntax and explicit port policy before resolving a host."""
    if not allowed_ports or any(
        type(port) is not int or not 1 <= port <= 65535
        for port in allowed_ports
    ):
        raise FetchPolicyError()

    if (
        not isinstance(value, str)
        or not value
        or any(char.isspace() or ord(char) < 32 or ord(char) == 127
               for char in value)
        or "\\" in value
    ):
        raise FetchURLRejected()

    try:
        parsed = urlsplit(value)
        host = parsed.hostname
        port = parsed.port
    except (ValueError, UnicodeError):
        raise FetchURLRejected() from None

    if (
        parsed.scheme not in ("http", "https")
        or not host
        or parsed.username is not None
        or parsed.password is not None
        or "%" in host
        or parsed.netloc.endswith(":")
    ):
        raise FetchURLRejected()

    host = host.lower()
    # Canonicalize a DNS root dot without accepting empty DNS labels.
    if host.endswith("."):
        host = host[:-1]

    try:
        literal = ip_address(host)
    except ValueError:
        literal = None

    if literal is not None:
        public_address(host)
        host = str(literal)
    else:
        try:
            host = host.encode("idna").decode("ascii").lower()
        except UnicodeError:
            raise FetchURLRejected() from None

        labels = host.split(".")
        if (
            len(host) > 253
            or any(
                not label or len(label) > 63
                or label.startswith("-") or label.endswith("-")
                or any(char not in "abcdefghijklmnopqrstuvwxyz0123456789-"
                       for char in label)
                for label in labels
            )
        ):
            raise FetchURLRejected()
        if (
            host == "localhost" or host.endswith(".localhost")
            or host == "metadata.google.internal"
        ):
            raise FetchDestinationBlocked()

    default_port = 443 if parsed.scheme == "https" else 80
    port = default_port if port is None else port
    if port not in allowed_ports:
        raise FetchDestinationBlocked()

    authority = f"[{host}]" if ":" in host else host
    if port != default_port:
        authority = f"{authority}:{port}"

    request_target = parsed.path or "/"
    if parsed.query:
        request_target += "?" + parsed.query

    return FetchTarget(
        scheme=parsed.scheme,
        host=host,
        port=port,
        request_target=request_target,
        host_header=authority,
    )
