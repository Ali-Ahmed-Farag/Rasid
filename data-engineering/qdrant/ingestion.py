"""Guarded ingestion boundary for DE-T-060 payloads.

There is no existing DE Qdrant writer in the repository, so this module is
the single ingestion entry point future writers must use. For every record
it first validates the payload with :func:`validate_payload`, then derives
the deterministic UUIDv5 point ID from the frozen identity contract, and
only then invokes the caller-supplied writer exactly once. Invalid
payloads and identity failures therefore never reach a writer. The writer
itself is a plain callable supplied by the caller; this module imports no
Qdrant client and performs no network access.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .identity import IdentityInputError, knowledge_base_point_id, report_point_id
from .payload import validate_payload

REASON_AMBIGUOUS_IDENTITY_INPUT = "AMBIGUOUS_IDENTITY_INPUT"
REASON_INVALID_WRITER = "INVALID_WRITER"


class IngestionGuardError(ValueError):
    """The ingestion guard was called in an ambiguous or invalid way."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class PreparedPoint:
    """A validated payload paired with its deterministic point ID."""

    point_id: uuid.UUID
    payload: dict[str, Any]


def prepare_point(
    payload: object,
    *,
    report_id: object = None,
    source_id: object = None,
    record_id: object = None,
) -> PreparedPoint:
    """Validate a payload and derive its point ID without calling any writer."""

    validated = validate_payload(payload)

    if validated["sourceType"] == "UserReports":
        if source_id is not None or record_id is not None:
            raise IngestionGuardError(REASON_AMBIGUOUS_IDENTITY_INPUT)
        point_id = report_point_id(report_id)
    else:
        if report_id is not None:
            raise IngestionGuardError(REASON_AMBIGUOUS_IDENTITY_INPUT)
        point_id = knowledge_base_point_id(source_id, record_id)

    return PreparedPoint(point_id=point_id, payload=validated)


def ingest_payload(
    payload: object,
    writer: Callable[[uuid.UUID, dict[str, Any]], Any],
    *,
    report_id: object = None,
    source_id: object = None,
    record_id: object = None,
) -> uuid.UUID:
    """Validate, derive identity, then call ``writer`` exactly once.

    Any validation or identity failure raises before the writer is invoked,
    so invalid records can never produce a partial or invalid write through
    this guard. Writer exceptions propagate unchanged to the caller.
    """

    prepared = prepare_point(
        payload,
        report_id=report_id,
        source_id=source_id,
        record_id=record_id,
    )
    if not callable(writer):
        raise IngestionGuardError(REASON_INVALID_WRITER)
    writer(prepared.point_id, prepared.payload)
    return prepared.point_id


__all__ = [
    "REASON_AMBIGUOUS_IDENTITY_INPUT",
    "REASON_INVALID_WRITER",
    "IngestionGuardError",
    "PreparedPoint",
    "ingest_payload",
    "prepare_point",
]
