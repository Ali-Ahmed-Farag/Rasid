"""Stop processing when the shared PII scrubber is unavailable or fails."""

from collections.abc import Callable
from types import MethodType

from rasid_ai.errors import ServiceError
from rasid_ai.unicode_privacy import reject_invisible_marks


def is_trusted_shared_scrubber(scrubber):
    """Recognize the version-validated shared implementation."""
    from rasid_ai.shared_pii import (
        SharedPii,
        EXPECTED_PATTERNS_VERSION,
    )

    if type(scrubber) is not MethodType:
        return False

    owner = scrubber.__self__

    return (
        type(owner) is SharedPii
        and scrubber.__func__ is SharedPii.scrub
        and owner.version == EXPECTED_PATTERNS_VERSION
    )


class SharedPiiTransform:
    """Scrub with shared PII before a trusted local transformation."""

    def __init__(self, scrubber, transform):
        if not is_trusted_shared_scrubber(scrubber):
            raise ServiceError("pii_scrub_failed")
        if not callable(transform):
            raise ServiceError("pii_scrub_failed")

        self._scrubber = scrubber
        self._transform = transform

    def __call__(self, text):
        cleaned = scrub_text(text, self._scrubber)
        transformed = self._transform(cleaned)
        return scrub_text(transformed, self._scrubber)


def scrub_text(
    text: str,
    scrubber: Callable[[str], str] | None,
) -> str:
    """Return scrubbed text without logging input or retaining a mapping.

    The supplied implementation must use the shared DE contract.
    A string result alone does not establish detection quality or parity.
    """
    trusted = (
        is_trusted_shared_scrubber(scrubber)
        or (
            type(scrubber) is SharedPiiTransform
            and is_trusted_shared_scrubber(scrubber._scrubber)
        )
    )

    if not trusted:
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

    if not trusted:
        reject_invisible_marks(result)

    return result
