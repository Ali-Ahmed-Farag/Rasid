"""Interim Unicode privacy restriction pending BD-95 approval."""

from rasid_ai.errors import ServiceError


BLOCKED_MARKS = frozenset(
    chr(code)
    for code in (
        0x00AD,
        0x061C,
        *range(0x200B, 0x2010),
        *range(0x202A, 0x202F),
        *range(0x2060, 0x2065),
        *range(0x2066, 0x206A),
        0xFEFF,
    )
)


def reject_invisible_marks(text: str) -> None:
    """Reject affected content without modifying or logging it."""
    if not isinstance(text, str):
        raise ServiceError("pii_scrub_failed")

    if any(mark in text for mark in BLOCKED_MARKS):
        raise ServiceError("pii_scrub_failed")
