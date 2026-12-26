"""Stop processing when the shared PII scrubber is unavailable or fails."""

from collections.abc import Callable

from rasid_ai.errors import ServiceError
from rasid_ai.unicode_privacy import reject_invisible_marks


def scrub_text(
    text: str,
    scrubber: Callable[[str], str] | None,
) -> str:
    """Return scrubbed text without logging input or retaining a mapping.

    The supplied implementation must use the shared DE contract.
    A string result alone does not establish detection quality or parity.
    """
    reject_invisible_marks(text)

    failed = scrubber is None or not isinstance(text, str)
    result = None

    if not failed:
        try:
            result = scrubber(text)
        except Exception:
            failed = True

    if failed or not isinstance(result, str):
        # Raise outside the exception handler to avoid chaining private errors.
        raise ServiceError("pii_scrub_failed") from None

    reject_invisible_marks(result)

    return result
