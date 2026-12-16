"""Keep request correlation separate from request content."""

from contextvars import ContextVar
from uuid import UUID, uuid4

REQUEST_TRACE_ID: ContextVar[UUID | None] = ContextVar(
    "rasid_request_trace_id",
    default=None,
)


def resolve_request_id(value: str | None) -> UUID:
    """Generate an absent ID or parse a supplied GUID without echoing input."""
    if value is None:
        return uuid4()
    if not isinstance(value, str):
        raise ValueError("Invalid request ID.")
    try:
        return UUID(value)
    except (ValueError, AttributeError):
        raise ValueError("Invalid request ID.") from None
