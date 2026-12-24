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
