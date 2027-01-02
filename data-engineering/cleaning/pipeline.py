"""Enforceable DE-T-030 cleaning pipeline (source gate -> scrub -> purpose output).

Stages, in order:
1. Validate source metadata with ``sources.registry.validate_record``.
2. Recompute source eligibility with ``sources.gate.evaluate``; require
   ``ACCEPTED`` and ``build_eligible=True`` or fail the whole batch closed.
   Before the gate, the supplied pattern set (if any) must match the
   authoritative contract's version and complete pattern content
   (id/regex/replacement, in order) or the batch fails closed; the
   verified authoritative pattern set is the one used for scrubbing.
3. Validate each content record against the authoritative Qdrant payload
   contract (``qdrant.payload.validate_payload``) — including the approved
   category enum — without mutating the input.
4. Reject purpose mismatches: every record must carry the execution purpose.
5. Scrub ``title``/``text`` fields with the approved DE-T-050 engine in its
   fixed normalization order; scrub failures reject the record.
   Metadata fields (``url``/``sourceName``/``license``) are never
   modified: PII-shaped content detected there rejects the record.
6. Emit an immutable, purpose-bound :class:`CleaningResult` (the cleaning
   receipt) wrapping the cleaned payloads plus a content-free quality
   report and processing lineage. The CLI prints only the reports; the
   payloads stay available to in-process programmatic callers through
   the typed result and must reach Qdrant only via the receipt-checked
   ingestion boundary.

A content record in this pipeline is a Qdrant payload object with an extra
pipeline-only ``purpose`` field. The emitted payload strips ``purpose`` and
is re-validated, so downstream builds only ever receive contract-valid
payloads. Source-level ``status`` is never trusted; eligibility is always
recomputed.
"""

from __future__ import annotations

import copy
from collections import Counter
from typing import Any

from pipelines.manifests import _PURPOSES
from pipelines.runlog import build_evidence
from pii.engine import ScrubFailedError, scrub
from pii.loader import ContractError, load_patterns
from qdrant.payload import PayloadValidationError, validate_payload
from sources.gate import (
    SCRUB_VERSION_MISMATCH,
    SCRUB_VERSION_MISSING,
    Decision,
    evaluate,
)
from sources.registry import (
    REGISTRY_SCHEMA_VERSION,
    default_patterns_path,
    validate_record,
)

from .receipt import CLEANING_PIPELINE_VERSION, CleaningResult
from .receipt import _PRODUCER_TOKEN as _CLEANING_PRODUCER_TOKEN

_SCRUB_VERSION_REASONS = frozenset({SCRUB_VERSION_MISSING, SCRUB_VERSION_MISMATCH})


def _solely_scrub_version_deferred(gate) -> bool:
    return bool(gate.reasons) and set(gate.reasons) <= _SCRUB_VERSION_REASONS


_CONTENT_FIELDS = frozenset(
    {
        "sourceType",
        "title",
        "url",
        "text",
        "category",
        "sourceName",
        "license",
        "datasetVersion",
        "ingestedAt",
        "purpose",
    }
)


class CleaningPipelineError(ValueError):
    """The pipeline failed closed before producing any build output."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def _pattern_triples(pattern_set) -> tuple[tuple[str, str, str], ...] | None:
    """Ordered (id, regex, replacement) triples of a pattern set, or None.

    Order is semantically relevant (BD-90 merge uses pattern-file order),
    so comparison is sequence equality, never set equality. Any missing
    or non-string component yields None (fail closed as a mismatch).
    """

    patterns = getattr(pattern_set, "patterns", None)
    if not isinstance(patterns, tuple):
        return None
    triples: list[tuple[str, str, str]] = []
    for pattern in patterns:
        triple = (
            getattr(pattern, "id", None),
            getattr(pattern, "regex", None),
            getattr(pattern, "replacement", None),
        )
        if any(type(part) is not str for part in triple):
            return None
        triples.append(triple)  # type: ignore[arg-type]
    return tuple(triples)


# Metadata fields are never modified: PII-shaped content in them
# rejects the record (preserving provenance and URL integrity).
_METADATA_FIELDS = ("url", "sourceName", "license")


def _metadata_pii_field(payload: dict[str, Any], pattern_set) -> str | None:
    """Return the first metadata field with detected PII, else None.

    Detection reuses the approved DE-T-050 engine: if scrubbing would
    change the value (or fails closed), the field carries PII-shaped
    content. Values are never logged or included in any reason string.
    """

    for field in _METADATA_FIELDS:
        value = payload[field]
        if value is None:
            continue
        try:
            detected = scrub(value, pattern_set)
        except ScrubFailedError:
            return field
        if detected != value:
            return field
    return None


def validate_content_record(record: object) -> tuple[str, ...]:
    """Validate one content record (payload fields + pipeline purpose)."""

    if type(record) is not dict:
        return ("CONTENT_NOT_OBJECT",)
    keys = set(record)
    if keys != _CONTENT_FIELDS:
        reasons: list[str] = []
        missing = sorted(_CONTENT_FIELDS - keys)
        extra = sorted(keys - _CONTENT_FIELDS)
        if missing:
            reasons.append("CONTENT_MISSING_FIELD:" + ",".join(missing))
        if extra:
            reasons.append("CONTENT_ADDITIONAL_FIELD:" + ",".join(extra))
        return tuple(reasons)
    purpose = record["purpose"]
    if type(purpose) is not str or purpose not in _PURPOSES:
        return ("PURPOSE_INVALID",)
    payload = {key: value for key, value in record.items() if key != "purpose"}
    try:
        validate_payload(payload)
    except PayloadValidationError as exc:
        field = exc.field or "payload"
        return (f"{exc.reason}:{field}",)
    return ()


def _authoritative_pattern_set(pattern_set):
    """Verify a supplied set against the authoritative contract; return it.

    The committed contract set is ALWAYS the returned runtime object: a
    caller-supplied version string is never proof of content integrity
    (version mismatch -> PATTERNS_VERSION_MISMATCH; ordered
    (id, regex, replacement) triple mismatch -> PATTERNS_CONTENT_MISMATCH;
    contract unreadable -> PATTERNS_CONTRACT_UNAVAILABLE). Shared by the
    Qdrant-shaped and baseline-shaped cleaning paths.
    """

    try:
        authoritative = load_patterns(default_patterns_path())
    except ContractError:
        raise CleaningPipelineError("PATTERNS_CONTRACT_UNAVAILABLE") from None
    if pattern_set is None:
        return authoritative
    if getattr(pattern_set, "version", None) != authoritative.version:
        raise CleaningPipelineError("PATTERNS_VERSION_MISMATCH")
    if _pattern_triples(pattern_set) != _pattern_triples(authoritative):
        raise CleaningPipelineError("PATTERNS_CONTENT_MISMATCH")
    return authoritative


def clean_records(
    source_record: object,
    records: Any,
    *,
    purpose: str,
    pattern_set=None,
) -> CleaningResult:
    """Clean content records from one source for one explicit purpose.

    Returns an immutable :class:`CleaningResult` receipt binding the
    cleaned payloads to ``purpose``, the accepted source identity and
    revision, the ``ACCEPTED`` source decision, the patterns version
    used, and the cleaning pipeline version. Raises
    :class:`CleaningPipelineError` (no output) when the source is
    ineligible or the batch shape is invalid. Per-record failures are
    counted in the quality report and never emitted.
    """

    if type(purpose) is not str or purpose not in _PURPOSES:
        raise CleaningPipelineError("PURPOSE_INVALID")
    if isinstance(records, (str, bytes, dict)) or not isinstance(records, list):
        raise CleaningPipelineError("RECORDS_NOT_LIST")

    errors = validate_record(source_record)
    if errors:
        raise CleaningPipelineError("SOURCE_SCHEMA_INVALID")
    assert isinstance(source_record, dict)

    # Pattern content integrity (all purposes): the authoritative
    # contract set is loaded and verified, and is always the runtime set
    # (shared guarantee with the baseline path).
    pattern_set = _authoritative_pattern_set(pattern_set)
    decision_record = copy.deepcopy(source_record)
    # Scrub-evidence timing (Source Gate contract): explicit "failed"
    # stays REJECTED and "not_run" stays DEFERRED exactly as supplied.
    # A historical "passed" at a missing/stale version is NOT stamped
    # current up front: refresh is allowed only after this pipeline
    # has actually scrubbed at least one record successfully with the
    # verified authoritative set (re-evaluated below, before any
    # receipt is built). Until then the gate sees the record as-is.
    scrub_status = decision_record["scrubStatus"]
    _needs_refresh = (
        scrub_status["result"] == "passed"
        and scrub_status["patternsVersion"] != pattern_set.version
    )
    gate = evaluate(decision_record, pattern_set.version)
    if gate.decision is Decision.REJECTED:
        raise CleaningPipelineError(f"SOURCE_NOT_ELIGIBLE:{gate.decision.value}")
    if _needs_refresh and not _solely_scrub_version_deferred(gate):
        raise CleaningPipelineError(f"SOURCE_NOT_ELIGIBLE:{gate.decision.value}")
    if not _needs_refresh and (
        gate.decision is not Decision.ACCEPTED or not gate.build_eligible
    ):
        raise CleaningPipelineError(f"SOURCE_NOT_ELIGIBLE:{gate.decision.value}")

    reason_counts: Counter[str] = Counter()
    accepted: list[dict[str, Any]] = []
    total = len(records)

    for raw_record in records:
        problems = validate_content_record(raw_record)
        if problems:
            for problem in problems:
                reason_counts[problem] += 1
            continue
        assert isinstance(raw_record, dict)
        if raw_record["purpose"] != purpose:
            reason_counts["PURPOSE_MISMATCH"] += 1
            continue

        payload = {
            key: value
            for key, value in raw_record.items()
            if key != "purpose"
        }
        metadata_field = _metadata_pii_field(payload, pattern_set)
        if metadata_field is not None:
            reason_counts[f"METADATA_PII:{metadata_field}"] += 1
            continue
        try:
            cleaned = copy.deepcopy(payload)
            cleaned["title"] = scrub(payload["title"], pattern_set)
            cleaned["text"] = scrub(payload["text"], pattern_set)
        except ScrubFailedError:
            reason_counts["SCRUB_FAILED"] += 1
            continue
        try:
            validated = validate_payload(cleaned)
        except PayloadValidationError as exc:
            field = exc.field or "payload"
            reason_counts[f"{exc.reason}:{field}"] += 1
            continue
        accepted.append(validated)

    if _needs_refresh:
        if not accepted:
            # No record reached successful scrub (empty batch, every
            # record rejected before scrub, or every scrub failed):
            # there is no actual scrub evidence to refresh from, so
            # no ACCEPTED decision or receipt may be issued.
            raise CleaningPipelineError("SOURCE_NOT_ELIGIBLE:DEFERRED")
        decision_record["scrubStatus"] = {
            "result": "passed",
            "patternsVersion": pattern_set.version,
        }
        gate = evaluate(decision_record, pattern_set.version)
        if gate.decision is not Decision.ACCEPTED or not gate.build_eligible:
            raise CleaningPipelineError(f"SOURCE_NOT_ELIGIBLE:{gate.decision.value}")

    quality = build_evidence(
        "quality-report",
        "ok" if accepted and len(accepted) == total else "partial",
        purpose=purpose,
        inputCount=total,
        acceptedCount=len(accepted),
        rejectedCount=total - len(accepted),
        rejectionReasons=dict(sorted(reason_counts.items())),
        sourceDecision=gate.decision.value,
        patternsVersion=pattern_set.version,
        registrySchemaVersion=REGISTRY_SCHEMA_VERSION,
        cleaningPipelineVersion=CLEANING_PIPELINE_VERSION,
    )
    lineage = build_evidence(
        "processing-lineage",
        "ok",
        purpose=purpose,
        sourceId=source_record["sourceId"],
        sourceVersion=source_record["version"],
        schemaVersion=REGISTRY_SCHEMA_VERSION,
        patternsVersion=pattern_set.version,
        cleaningPipelineVersion=CLEANING_PIPELINE_VERSION,
        sourceDecision=gate.decision.value,
        acceptedCount=len(accepted),
        rejectedCount=total - len(accepted),
    )
    return CleaningResult(
        purpose=purpose,
        source_id=source_record["sourceId"],
        source_version=source_record["version"],
        source_decision=gate.decision.value,
        patterns_version=pattern_set.version,
        cleaning_pipeline_version=CLEANING_PIPELINE_VERSION,
        payloads=accepted,
        quality_report=quality,
        lineage=lineage,
        _producer_token=_CLEANING_PRODUCER_TOKEN,
    )


__all__ = [
    "CLEANING_PIPELINE_VERSION",
    "CleaningPipelineError",
    "CleaningResult",
    "clean_records",
    "validate_content_record",
]
