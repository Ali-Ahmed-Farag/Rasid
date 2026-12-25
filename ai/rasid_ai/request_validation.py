"""Validate analysis requests without exposing input content."""

from rasid_ai.errors import ServiceError


def validate_text_request(payload: object) -> str:
    """Validate text against the active OpenAPI request schema."""
    if type(payload) is not dict:
        raise ServiceError("validation_error")

    content = payload.get("content")

    if type(content) is not str:
        raise ServiceError("validation_error")

    if not 1 <= len(content) <= 4000:
        raise ServiceError("validation_error")

    if not content.strip():
        raise ServiceError("validation_error")

    try:
        content.encode("utf-8")
    except UnicodeError:
        raise ServiceError("validation_error") from None

    return content


def validate_link_request(payload: object) -> str:
    """Validate an HTTP URL without authorizing network access."""
    import re
    from jsonschema import FormatChecker
    from rasid_ai.link_selection import select_links

    if type(payload) is not dict:
        raise ServiceError("validation_error")

    url = payload.get("url")

    if type(url) is not str or not 1 <= len(url) <= 2048:
        raise ServiceError("validation_error")

    if any(
        char.isspace() or ord(char) < 32 or ord(char) == 127
        for char in url
    ) or "\\" in url:
        raise ServiceError("validation_error")

    pattern = r"^[hH][tT][tT][pP][sS]?://[^/@\s?#]+(?:[/?#][^\s]*)?$"

    if not re.fullmatch(pattern, url):
        raise ServiceError("validation_error")

    try:
        url.encode("utf-8")

        if not FormatChecker().conforms(url, "uri"):
            raise ValueError()

        selected = select_links(
            input_url=url,
            extracted_links=[],
        )

        if len(selected) != 1:
            raise ValueError()

    except (ValueError, UnicodeError, ServiceError):
        raise ServiceError("validation_error") from None

    return url
