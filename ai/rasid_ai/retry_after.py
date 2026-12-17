"""Validate Retry-After values without retaining invalid provider headers."""

import re
from datetime import timezone
from email.utils import format_datetime, parsedate_to_datetime


def clean_retry_after(value: str | None) -> str | None:
    """Return canonical delay-seconds or an HTTP date; reject unsafe values."""
    if (
        not isinstance(value, str)
        or not value
        or len(value) > 128
        or any(ord(char) < 32 or ord(char) > 126 for char in value)
    ):
        return None

    value = value.strip()
    if re.fullmatch(r"[0-9]+", value):
        return str(int(value))

    try:
        parsed = parsedate_to_datetime(value)
        if parsed.tzinfo is None:
            return None
        return format_datetime(parsed.astimezone(timezone.utc), usegmt=True)
    except (ValueError, TypeError, OverflowError):
        return None
