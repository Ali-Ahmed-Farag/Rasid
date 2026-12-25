"""Authenticate internal analysis requests without exposing service keys."""

import hmac

from fastapi import Request

from rasid_ai.errors import ServiceError


def require_service_key(
    request: Request,
    *,
    expected_key: str | None,
) -> None:
    """Reject missing, repeated or incorrect service credentials."""
    if not isinstance(expected_key, str) or not expected_key.strip():
        raise ServiceError("ai_unavailable")

    supplied = request.headers.getlist("X-Service-Key")

    if len(supplied) != 1 or not supplied[0]:
        raise ServiceError("unauthorized")

    if not hmac.compare_digest(
        supplied[0].encode("utf-8"),
        expected_key.encode("utf-8"),
    ):
        raise ServiceError("unauthorized")
