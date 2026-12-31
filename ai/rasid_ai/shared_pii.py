"""Integrate the approved shared DE PII reference implementation."""

from pathlib import Path

from rasid_ai.errors import ServiceError

EXPECTED_PATTERNS_VERSION = "1.3.0"


class SharedPiiLoadError(RuntimeError):
    """Report configuration failure without exposing file contents."""


class SharedPii:
    """Retain a validated pattern set without retaining request content."""

    def __init__(self, path):
        try:
            from pii import load_patterns, scrub

            if not isinstance(path, (str, Path)) or not path:
                raise ValueError()

            patterns = load_patterns(path)

            if patterns.version != EXPECTED_PATTERNS_VERSION:
                raise ValueError()

        except Exception:
            raise SharedPiiLoadError(
                "Shared PII initialization failed."
            ) from None

        self._patterns = patterns
        self._scrub = scrub

    @property
    def version(self):
        return self._patterns.version

    def __repr__(self):
        return "<SharedPii validated patterns>"

    def scrub(self, content):
        if not isinstance(content, str):
            raise ServiceError("pii_scrub_failed")

        failed = False
        result = None

        try:
            result = self._scrub(content, self._patterns)
        except Exception:
            failed = True

        if failed or not isinstance(result, str):
            raise ServiceError("pii_scrub_failed") from None

        return result


def initialize_shared_pii(path, *, logger):
    """Emit version metadata only after successful validation."""
    try:
        instance = SharedPii(path)
    except SharedPiiLoadError:
        logger.error(
            "Shared PII initialization failed",
            extra={"error_code": "pii_scrub_failed"},
        )
        raise

    logger.info(
        "Shared PII initialized",
        extra={"patterns_version": instance.version},
    )

    return instance
