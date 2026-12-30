"""Structured, content-free run logging and evidence (DE-NFR-006).

Events carry only safe metadata: action names, counts, statuses, version
labels, dates, and stable reason codes. They never carry file contents,
record texts, PII, connection strings, secrets, or arbitrary exception
messages.
"""

from __future__ import annotations

import json
import math
import sys
from datetime import date, datetime, timezone
from typing import Any, TextIO

_ALLOWED_PRIMITIVES = (str, int, float, bool, type(None))


class RunLogger:
    """Emit one JSON object per line to a stream (stderr by default)."""

    def __init__(self, stream: TextIO | None = None) -> None:
        self._stream = stream if stream is not None else sys.stderr

    def emit(self, event: str, **fields: Any) -> None:
        if not isinstance(event, str) or not event:
            raise ValueError("event must be a non-empty string")
        record: dict[str, Any] = {"event": event}
        for key, value in fields.items():
            if not isinstance(key, str) or not key:
                raise ValueError("field names must be non-empty strings")
            if not isinstance(value, _ALLOWED_PRIMITIVES) and not isinstance(value, list):
                raise ValueError(f"field {key} must be a safe primitive or list")
            if isinstance(value, list) and any(
                not isinstance(item, _ALLOWED_PRIMITIVES) for item in value
            ):
                raise ValueError(f"field {key} list items must be safe primitives")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"field {key} must be a finite number")
            record[key] = value
        self._stream.write(
            json.dumps(record, ensure_ascii=False, sort_keys=True, allow_nan=False)
            + "\n"
        )
        self._stream.flush()


def build_evidence(
    action: str,
    status: str,
    **fields: Any,
) -> dict[str, Any]:
    """Return a JSON-serializable, content-free run evidence object."""

    evidence: dict[str, Any] = {
        "action": action,
        "status": status,
        "schemaVersion": 1,
    }
    for key, value in fields.items():
        if isinstance(value, date):
            evidence[key] = value.isoformat()
        elif isinstance(value, datetime):
            evidence[key] = value.astimezone(timezone.utc).isoformat()
        else:
            evidence[key] = value
    return evidence
