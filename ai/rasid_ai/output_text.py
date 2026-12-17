"""Reject unsupported display formatting without rewriting explanations."""

import re

from rasid_ai.errors import ServiceError


URL_MARKER = re.compile(r"\b[a-z][a-z0-9+.-]*://|\bwww\.", re.IGNORECASE)
LINE_MARKER = re.compile(r"(?m)^\s*(?:#{1,6}\s|[-+]\s|[0-9]+[.)]\s)")


def validate_display_text(value: str) -> None:
    """Require the conservative display subset used by this service.

    This checks formatting only. It does not detect phones or guarantee PII
    removal, factual support, language quality or the absence of every
    possible URL representation.
    """
    if (
        not isinstance(value, str)
        or not value.strip()
        or any(char in value for char in "<>`*_~[]")
        or any(ord(char) < 32 and char not in "\n\r\t" for char in value)
        or URL_MARKER.search(value)
        or LINE_MARKER.search(value)
    ):
        raise ServiceError("internal_error")
