"""Fail-closed Qdrant ingestion boundary (DE-T-030 Phase 1B.3.2).

There is currently **no production Qdrant client/writer in this
repository**, and this module deliberately does not invent one. The
Phase 1B.3 design let callers wrap an arbitrary callable in a
destination-labeled wrapper; the Phase 1B.3.1 audit proved an ordinary
caller could thereby obtain a ``claims_current``-labeled writer around
a callable actually writing elsewhere. That public construction path
has been removed: no public API accepts a caller-supplied callable as
a trusted destination-bound writer, and no writer parameter remains
on the write entry point at all.

Interim fail-closed behavior:

- :func:`prepare_point` is retained as the safe non-writing path. It
  re-validates the destination binding metadata (built from the
  authoritative embedding configuration by :func:`claims_current_binding`),
  the typed cleaning receipt (producer token, bound ``kb`` purpose —
  the only Qdrant-eligible purpose in the closed mapping — ``ACCEPTED``
  source decision, current PII patterns version, pipeline version,
  accepted-source provenance), and the payload schema, then derives
  the deterministic UUIDv5 point identity. It calls no writer.
- :func:`ingest_payload` performs the same validation via
  :func:`prepare_point` and then fails closed with
  ``WRITER_UNAVAILABLE``: no trusted production writer implementation
  exists yet, so no write is ever attempted and no callable is ever
  invoked on this path. Earlier, deterministic failures (invalid
  receipt, non-Qdrant purpose, destination-metadata mismatch,
  identity errors) take precedence in that order.

Future work (not this module today): a concrete DE-owned Qdrant
writer must be constructed internally from authoritative configuration
— owning its client and resolving the approved ``claims_current``
alias itself — and only then may the write path be re-enabled behind
that DE-owned type. Accepting an arbitrary caller callable and
labeling it with trusted destination metadata must not return.

Trust limitation (unchanged): receipts/bindings are in-process typed
provenance, re-validated on every call; no authenticity contract
exists in DE today and none is invented here, and no protection
against malicious same-process code is claimed. There is no
deserialization path. This module performs no network access and uses
no Qdrant client (reading the local shared PII patterns contract and
embedding config is the only file access).
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pipelines.manifests import _PURPOSES
from sources.embedding_candidate import CandidateConfigError, load_candidate_config
from sources.registry import RegistryError, load_current_patterns_version

from cleaning.receipt import CLEANING_PIPELINE_VERSION, CleaningResult
from cleaning.receipt import _PRODUCER_TOKEN
from cleaning.receipt import is_qdrant_purpose

from .identity import IdentityInputError, knowledge_base_point_id, report_point_id
from .payload import validate_payload

REASON_AMBIGUOUS_IDENTITY_INPUT = "AMBIGUOUS_IDENTITY_INPUT"
REASON_INVALID_CLEANING_RESULT = "INVALID_CLEANING_RESULT"
REASON_PURPOSE_NOT_QDRANT_ELIGIBLE = "PURPOSE_NOT_QDRANT_ELIGIBLE"
REASON_SOURCE_NOT_ACCEPTED = "SOURCE_NOT_ACCEPTED"
REASON_PATTERNS_VERSION_MISMATCH = "PATTERNS_VERSION_MISMATCH"
REASON_CURRENT_PATTERNS_UNAVAILABLE = "CURRENT_PATTERNS_UNAVAILABLE"
REASON_CLEANING_PIPELINE_VERSION_MISMATCH = "CLEANING_PIPELINE_VERSION_MISMATCH"
REASON_INVALID_PAYLOAD_INDEX = "INVALID_PAYLOAD_INDEX"
REASON_DESTINATION_MISMATCH = "DESTINATION_MISMATCH"
REASON_DESTINATION_UNAVAILABLE = "DESTINATION_UNAVAILABLE"
REASON_WRITER_UNAVAILABLE = "WRITER_UNAVAILABLE"

APPROVED_QDRANT_ALIAS = "claims_current"
APPROVED_QDRANT_PURPOSE = "kb"

_COLLECTION_NAME_RE = re.compile(r"claims_v1_[a-z0-9-]+")


class IngestionGuardError(ValueError):
    """The ingestion guard was called in an ambiguous or invalid way."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def _binding_fields_valid(alias: object, purpose: object, collection: object) -> bool:
    return (
        type(alias) is str
        and alias == APPROVED_QDRANT_ALIAS
        and type(purpose) is str
        and purpose == APPROVED_QDRANT_PURPOSE
        and type(collection) is str
        and _COLLECTION_NAME_RE.fullmatch(collection) is not None
    )


@dataclass(frozen=True)
class QdrantDestinationBinding:
    """Destination metadata resolved from authoritative configuration.

    This is data for the non-writing ``prepare_point`` path and for a
    future DE-owned writer; by itself it grants no write capability
    and wraps no callable. Construction validates against the approved
    alias/purpose and the canonical collection naming rule.
    """

    destination_alias: str
    destination_purpose: str
    collection_name: str

    def __post_init__(self) -> None:
        if not _binding_fields_valid(
            self.destination_alias, self.destination_purpose, self.collection_name
        ):
            raise IngestionGuardError(REASON_DESTINATION_MISMATCH)


def _validate_binding(binding: object) -> QdrantDestinationBinding:
    if type(binding) is not QdrantDestinationBinding:
        raise IngestionGuardError(REASON_DESTINATION_MISMATCH)
    try:
        alias = binding.destination_alias
        purpose = binding.destination_purpose
        collection = binding.collection_name
    except AttributeError:
        raise IngestionGuardError(REASON_DESTINATION_MISMATCH) from None
    if not _binding_fields_valid(alias, purpose, collection):
        raise IngestionGuardError(REASON_DESTINATION_MISMATCH)
    # Syntactic validity is not authority: the supplied binding must
    # equal the complete expected binding re-derived from the
    # canonical embedding configuration (claims_current / kb /
    # claims_v1_<modelSlug>). A caller-constructed or forged binding
    # with a regex-valid but incorrect collection therefore fails
    # here, and an unloadable/invalid canonical config fails closed
    # as DESTINATION_UNAVAILABLE (via claims_current_binding) with
    # no fallback destination.
    expected = claims_current_binding()
    if (alias, purpose, collection) != (
        expected.destination_alias,
        expected.destination_purpose,
        expected.collection_name,
    ):
        raise IngestionGuardError(REASON_DESTINATION_MISMATCH)
    return binding


def claims_current_binding(
    config_path: str | Path | None = None,
) -> QdrantDestinationBinding:
    """Build the approved destination binding from authoritative config.

    Resolves ``claims_current`` and derives ``claims_v1_<modelSlug>``
    from the existing shared embedding configuration. Fails closed
    with ``DESTINATION_UNAVAILABLE`` when that configuration cannot be
    loaded — no fallback destination is invented.
    """

    try:
        config = load_candidate_config(config_path)
    except CandidateConfigError:
        raise IngestionGuardError(REASON_DESTINATION_UNAVAILABLE) from None
    return QdrantDestinationBinding(
        destination_alias=APPROVED_QDRANT_ALIAS,
        destination_purpose=APPROVED_QDRANT_PURPOSE,
        collection_name=f"claims_v1_{config.model_slug}",
    )


@dataclass(frozen=True)
class PreparedPoint:
    """A validated payload paired with its deterministic point ID.

    Provenance/destination fields default to empty for construction
    compatibility; points returned by :func:`prepare_point` always
    carry the full bound cleaning provenance and destination identity.
    """

    point_id: uuid.UUID
    payload: dict[str, Any]
    purpose: str = ""
    source_id: str = ""
    source_version: str = ""
    patterns_version: str = ""
    cleaning_pipeline_version: str = ""
    destination_alias: str = ""
    collection_name: str = ""


def _current_patterns_version() -> str:
    try:
        return load_current_patterns_version()
    except RegistryError:
        raise IngestionGuardError(REASON_CURRENT_PATTERNS_UNAVAILABLE) from None


def _validated_receipt_payload(
    result: object,
    *,
    payload_index: object,
) -> dict[str, Any]:
    """Re-validate a cleaning receipt and return one validated payload copy.

    Every check runs before any point identity is derived. Receipt
    fields are read defensively: a forged instance (e.g. built via
    ``object.__new__`` without the producer token, or with
    missing/invalid fields) is rejected here even though it never went
    through ``CleaningResult.__init__``.
    """

    if type(result) is not CleaningResult:
        raise IngestionGuardError(REASON_INVALID_CLEANING_RESULT)
    try:
        producer_token = result._producer_token
        purpose = result.purpose
        source_id = result.source_id
        source_version = result.source_version
        source_decision = result.source_decision
        patterns_version = result.patterns_version
        pipeline_version = result.cleaning_pipeline_version
        payloads = result._payloads
    except AttributeError:
        raise IngestionGuardError(REASON_INVALID_CLEANING_RESULT) from None
    if producer_token is not _PRODUCER_TOKEN:
        raise IngestionGuardError(REASON_INVALID_CLEANING_RESULT)
    if type(purpose) is not str or purpose not in _PURPOSES:
        raise IngestionGuardError(REASON_INVALID_CLEANING_RESULT)
    if not is_qdrant_purpose(purpose):
        raise IngestionGuardError(REASON_PURPOSE_NOT_QDRANT_ELIGIBLE)
    if type(source_decision) is not str or source_decision != "ACCEPTED":
        raise IngestionGuardError(REASON_SOURCE_NOT_ACCEPTED)
    if (
        type(source_id) is not str
        or not source_id.strip()
        or type(source_version) is not str
        or not source_version.strip()
    ):
        raise IngestionGuardError(REASON_INVALID_CLEANING_RESULT)
    if type(patterns_version) is not str or patterns_version != (
        _current_patterns_version()
    ):
        raise IngestionGuardError(REASON_PATTERNS_VERSION_MISMATCH)
    if (
        type(pipeline_version) is not str
        or pipeline_version != CLEANING_PIPELINE_VERSION
    ):
        raise IngestionGuardError(REASON_CLEANING_PIPELINE_VERSION_MISMATCH)
    if type(payloads) is not tuple:
        raise IngestionGuardError(REASON_INVALID_CLEANING_RESULT)
    if type(payload_index) is not int or not (0 <= payload_index < len(payloads)):
        raise IngestionGuardError(REASON_INVALID_PAYLOAD_INDEX)
    return validate_payload(payloads[payload_index])


def prepare_point(
    cleaned: object,
    *,
    binding: object,
    payload_index: int = 0,
    report_id: object = None,
    source_id: object = None,
    record_id: object = None,
) -> PreparedPoint:
    """Validate binding + receipt + payload; derive point ID (no writer).

    ``cleaned`` must be a ``kb`` :class:`CleaningResult` and ``binding``
    a validated ``claims_current`` destination binding; bare payload
    dictionaries and non-Qdrant purposes are rejected. Point identity
    derivation is unchanged. No write of any kind occurs here.
    """

    validated_binding = _validate_binding(binding)
    validated = _validated_receipt_payload(cleaned, payload_index=payload_index)
    assert type(cleaned) is CleaningResult

    if validated["sourceType"] == "UserReports":
        if source_id is not None or record_id is not None:
            raise IngestionGuardError(REASON_AMBIGUOUS_IDENTITY_INPUT)
        point_id = report_point_id(report_id)
    else:
        if report_id is not None:
            raise IngestionGuardError(REASON_AMBIGUOUS_IDENTITY_INPUT)
        point_id = knowledge_base_point_id(source_id, record_id)

    return PreparedPoint(
        point_id=point_id,
        payload=validated,
        purpose=cleaned.purpose,
        source_id=cleaned.source_id,
        source_version=cleaned.source_version,
        patterns_version=cleaned.patterns_version,
        cleaning_pipeline_version=cleaned.cleaning_pipeline_version,
        destination_alias=validated_binding.destination_alias,
        collection_name=validated_binding.collection_name,
    )


def ingest_payload(
    cleaned: object,
    *,
    payload_index: int = 0,
    report_id: object = None,
    source_id: object = None,
    record_id: object = None,
) -> uuid.UUID:
    """Fail-closed write entry point: always ``WRITER_UNAVAILABLE``.

    There is no trusted production Qdrant writer implementation in
    this repository, and this boundary accepts no caller-supplied
    callable, so no write can occur. The receipt, destination binding
    (resolved from authoritative configuration), payload, and identity
    are validated first — deterministic failures for invalid receipts,
    non-Qdrant purposes, destination-metadata mismatches, and identity
    errors therefore still take precedence — and only a fully valid
    ``kb`` attempt reaches the terminal ``WRITER_UNAVAILABLE`` failure.
    """

    prepare_point(
        cleaned,
        binding=claims_current_binding(),
        payload_index=payload_index,
        report_id=report_id,
        source_id=source_id,
        record_id=record_id,
    )
    raise IngestionGuardError(REASON_WRITER_UNAVAILABLE)


__all__ = [
    "APPROVED_QDRANT_ALIAS",
    "APPROVED_QDRANT_PURPOSE",
    "REASON_AMBIGUOUS_IDENTITY_INPUT",
    "REASON_CLEANING_PIPELINE_VERSION_MISMATCH",
    "REASON_CURRENT_PATTERNS_UNAVAILABLE",
    "REASON_DESTINATION_MISMATCH",
    "REASON_DESTINATION_UNAVAILABLE",
    "REASON_INVALID_CLEANING_RESULT",
    "REASON_INVALID_PAYLOAD_INDEX",
    "REASON_PATTERNS_VERSION_MISMATCH",
    "REASON_PURPOSE_NOT_QDRANT_ELIGIBLE",
    "REASON_SOURCE_NOT_ACCEPTED",
    "REASON_WRITER_UNAVAILABLE",
    "IngestionGuardError",
    "PreparedPoint",
    "QdrantDestinationBinding",
    "claims_current_binding",
    "ingest_payload",
    "prepare_point",
]
