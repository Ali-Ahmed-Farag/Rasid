"""Normalize extracted links without fetching or resolving them."""

from urllib.parse import urlsplit, urlunsplit

from rasid_ai.errors import ServiceError


def normalize_links(values: list[str]) -> list[str]:
    """Preserve appearance order, remove credentials/fragments and deduplicate.

    Output contains at most five links. H-05 must still run before fetching.
    """
    failed = False
    result = []
    try:
        if type(values) is not list:
            raise ValueError("Invalid link list.")
        seen = set()
        for value in values:
            if (
                not isinstance(value, str)
                or not value
                or any(char.isspace() or ord(char) < 32 or ord(char) == 127
                       for char in value)
                or "\\" in value
            ):
                raise ValueError("Invalid link.")

            parsed = urlsplit(value)
            host = parsed.hostname
            if parsed.scheme not in ("http", "https") or not host:
                raise ValueError("Invalid link.")
            if "%" in host or parsed.netloc.endswith(":"):
                raise ValueError("Invalid host or port.")

            host = host.lower()
            authority = f"[{host}]" if ":" in host else host
            if parsed.port is not None:
                authority += f":{parsed.port}"

            normalized = urlunsplit((
                parsed.scheme.lower(), authority,
                parsed.path, parsed.query, "",
            ))
            if len(normalized) > 2048:
                raise ValueError("Link exceeds contract limit.")
            if normalized not in seen:
                seen.add(normalized)
                result.append(normalized)
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return result[:5]
