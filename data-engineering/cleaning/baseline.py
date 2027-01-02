"""DE-owned baseline record contract and typed cleaning path (Phase 1C.4).

This is the dedicated baseline-artifact representation for approved
baseline sources (AFND). It is NOT the Qdrant payload contract and is
never converted into it: baseline records have their own frozen field
set that preserves source semantics exactly:

- ``title``: the article title as recorded by the source dataset.
- ``text``: the article text, PII-scrubbed with the authoritative
  shared patterns (same engine, same fixed normalization order as the
  payload path). ``title`` is scrubbed too.
- ``publishedAt``: the source's publication value verbatim. It is NEVER
  mapped to ``ingestedAt`` and no ingest-time is invented; it must
  parse as an ISO date/datetime.
- ``sourceId``: the dataset's anonymized publisher identifier
  (``source_N``) preserved exactly — no URL is fabricated from it.
- ``label``: the exact source-level label, one of
  ``credible | not credible | undecided``. These values are NEVER
  mapped to the payload ``category`` enum and no class may be dropped
  or balanced by the cleaner.
- ``labelScope``: the constant ``source``, recording explicitly that
  each article inherits its label from its source classification (weak
  supervision), not per-article verification.

Trust and integrity guarantees mirror ``cleaning.pipeline``: the same
authoritative source gate (``sources.gate.evaluate``, ``ACCEPTED`` +
``build_eligible`` only), the same pattern-contract content verification
(``_authoritative_pattern_set``), immutable typed results with defensive
copies, content-free quality/lineage evidence, and per-record fail-closed
rejection. The producer token guards accidental construction through the
supported API only; it is NOT cryptographic authenticity and private
module names are not inaccessible to same-process code.

This is a DE data-delivery representation only: it does not constitute a
DS training approval or any production baseline verdict, and it makes no
legal/licence-compliance claim.
"""

from __future__ import annotations

import copy
from collections import Counter
from datetime import date, datetime
from typing import Any

from pipelines.runlog import build_evidence
from pii.engine import ScrubFailedError, scrub
from sources.registry import REGISTRY_SCHEMA_VERSION, validate_record
from sources.gate import Decision, evaluate

from .pipeline import (
    CleaningPipelineError,
    _authoritative_pattern_set,
    _solely_scrub_version_deferred,
)
from .receipt import CLEANING_PIPELINE_VERSION

BASELINE_PURPOSE = "baseline"
BASELINE_LABELS = frozenset({"credible", "not credible", "undecided"})
BASELINE_LABEL_SCOPE = "source"  # DS-approved constant (Phase 1C.5)
BASELINE_FIELDS = (
    "title",
    "text",
    "publishedAt",
    "sourceId",
    "label",
    "labelScope",
)

# Same trust model and limitation as the receipt producer token in
# cleaning/receipt.py: supported-API accidental-construction guard, not
# authenticity against deliberate same-process code.
_BASELINE_PRODUCER_TOKEN = object()


class BaselineCleaningError(ValueError):
    """The baseline cleaning path failed closed before any output."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class BaselineResult:
    """Immutable, baseline-bound result of one trusted baseline batch.

    Produced by :func:`clean_baseline_records` (the supported producer;
    see the module trust model). Binds the cleaned baseline records to
    purpose ``baseline``, the accepted source identity/revision, the
    ``ACCEPTED`` decision, the verified patterns version, and the
    cleaning pipeline version, with content-free reports.
    """

    __slots__ = (
        "_purpose",
        "_source_id",
        "_source_version",
        "_source_decision",
        "_patterns_version",
        "_cleaning_pipeline_version",
        "_records",
        "_quality_report",
        "_lineage",
        "_producer_token",
    )

    def __init__(
        self,
        *,
        purpose: str,
        source_id: str,
        source_version: str,
        source_decision: str,
        patterns_version: str,
        cleaning_pipeline_version: str,
        records,
        quality_report: dict[str, Any],
        lineage: dict[str, Any],
        _producer_token: object = None,
    ) -> None:
        if _producer_token is not _BASELINE_PRODUCER_TOKEN:
            raise TypeError(
                "BaselineResult must be produced by cleaning.baseline.clean_baseline_records"
            )
        if purpose != BASELINE_PURPOSE:
            raise TypeError("BaselineResult purpose must be 'baseline'")
        for name, value in (
            ("source_id", source_id),
            ("source_version", source_version),
            ("source_decision", source_decision),
            ("patterns_version", patterns_version),
            ("cleaning_pipeline_version", cleaning_pipeline_version),
        ):
            if type(value) is not str or not value.strip():
                raise TypeError(f"BaselineResult {name} must be a non-empty string")
        if type(quality_report) is not dict or type(lineage) is not dict:
            raise TypeError("BaselineResult quality_report and lineage must be dicts")
        copied = tuple(copy.deepcopy(record) for record in records)
        for record in copied:
            if type(record) is not dict:
                raise TypeError("BaselineResult records must be dicts")
        object.__setattr__(self, "_purpose", purpose)
        object.__setattr__(self, "_source_id", source_id)
        object.__setattr__(self, "_source_version", source_version)
        object.__setattr__(self, "_source_decision", source_decision)
        object.__setattr__(self, "_patterns_version", patterns_version)
        object.__setattr__(self, "_cleaning_pipeline_version", cleaning_pipeline_version)
        object.__setattr__(self, "_records", copied)
        object.__setattr__(self, "_quality_report", copy.deepcopy(quality_report))
        object.__setattr__(self, "_lineage", copy.deepcopy(lineage))
        object.__setattr__(self, "_producer_token", _producer_token)

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("BaselineResult is immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError("BaselineResult is immutable")

    @property
    def purpose(self) -> str:
        return self._purpose

    @property
    def source_id(self) -> str:
        return self._source_id

    @property
    def source_version(self) -> str:
        return self._source_version

    @property
    def source_decision(self) -> str:
        return self._source_decision

    @property
    def patterns_version(self) -> str:
        return self._patterns_version

    @property
    def cleaning_pipeline_version(self) -> str:
        return self._cleaning_pipeline_version

    @property
    def records(self) -> tuple[dict[str, Any], ...]:
        return tuple(copy.deepcopy(record) for record in self._records)

    @property
    def quality_report(self) -> dict[str, Any]:
        return copy.deepcopy(self._quality_report)

    @property
    def lineage(self) -> dict[str, Any]:
        return copy.deepcopy(self._lineage)

    def __eq__(self, other: object) -> bool:
        if type(other) is not BaselineResult:
            return NotImplemented
        return (
            self._purpose == other._purpose
            and self._source_id == other._source_id
            and self._source_version == other._source_version
            and self._source_decision == other._source_decision
            and self._patterns_version == other._patterns_version
            and self._cleaning_pipeline_version == other._cleaning_pipeline_version
            and self._records == other._records
            and self._quality_report == other._quality_report
            and self._lineage == other._lineage
        )

    def __repr__(self) -> str:
        # Content-free: never renders record text.
        return (
            "BaselineResult("
            f"purpose={self._purpose!r}, source_id={self._source_id!r}, "
            f"source_decision={self._source_decision!r}, "
            f"patterns_version={self._patterns_version!r}, "
            f"record_count={len(self._records)})"
        )


def _is_valid_published_at(value: object) -> bool:
    if type(value) is not str or not value.strip():
        return False
    try:
        datetime.fromisoformat(value)
        return True
    except ValueError:
        pass
    if len(value) == 10:
        try:
            date.fromisoformat(value)
            return True
        except ValueError:
            return False
    return False


def validate_baseline_record(record: object) -> tuple[str, ...]:
    """Validate one baseline record shape; content never echoed."""

    if type(record) is not dict:
        return ("BASELINE_NOT_OBJECT",)
    if set(record) != set(BASELINE_FIELDS):
        return ("BASELINE_SHAPE_INVALID",)
    reasons: list[str] = []
    for field in ("title", "text", "sourceId"):
        if type(record[field]) is not str or not record[field].strip():
            reasons.append(f"BASELINE_{field.upper()}_INVALID")
    if not _is_valid_published_at(record["publishedAt"]):
        reasons.append("BASELINE_PUBLISHEDAT_INVALID")
    if record["label"] not in BASELINE_LABELS:
        reasons.append("BASELINE_LABEL_INVALID")
    if record["labelScope"] != BASELINE_LABEL_SCOPE:
        reasons.append("BASELINE_LABEL_SCOPE_INVALID")
    return tuple(reasons)


def clean_baseline_records(
    source_record: object,
    records: Any,
    *,
    purpose: str,
    pattern_set=None,
) -> BaselineResult:
    """Clean baseline records from one accepted source (purpose fixed).

    Fail-closed: an ineligible source or malformed batch raises before
    any output; per-record failures are counted and never emitted. No
    label may be dropped wholesale by policy here: dropping is only
    ever per-record fail-closed validation.
    """

    if purpose != BASELINE_PURPOSE:
        raise BaselineCleaningError("BASELINE_PURPOSE_REQUIRED")
    if isinstance(records, (str, bytes, dict)) or not isinstance(records, list):
        raise BaselineCleaningError("RECORDS_NOT_LIST")

    errors = validate_record(source_record)
    if errors:
        raise BaselineCleaningError("SOURCE_SCHEMA_INVALID")
    assert isinstance(source_record, dict)

    try:
        pattern_set = _authoritative_pattern_set(pattern_set)
    except CleaningPipelineError as exc:
        raise BaselineCleaningError(exc.reason) from None

    decision_record = copy.deepcopy(source_record)
    # Scrub-evidence timing (Source Gate contract): explicit "failed"
    # stays REJECTED and "not_run" stays DEFERRED exactly as supplied.
    # A historical "passed" at a missing/stale version is NOT stamped
    # current up front: refresh is allowed only after this path has
    # actually scrubbed at least one record successfully with the
    # verified authoritative set (re-evaluated below, before any
    # receipt is built). Until then the gate sees the record as-is.
    scrub_status = decision_record["scrubStatus"]
    _needs_refresh = (
        scrub_status["result"] == "passed"
        and scrub_status["patternsVersion"] != pattern_set.version
    )
    gate = evaluate(decision_record, pattern_set.version)
    if gate.decision is Decision.REJECTED:
        raise BaselineCleaningError(f"SOURCE_NOT_ELIGIBLE:{gate.decision.value}")
    if _needs_refresh and not _solely_scrub_version_deferred(gate):
        raise BaselineCleaningError(f"SOURCE_NOT_ELIGIBLE:{gate.decision.value}")
    if not _needs_refresh and (
        gate.decision is not Decision.ACCEPTED or not gate.build_eligible
    ):
        raise BaselineCleaningError(f"SOURCE_NOT_ELIGIBLE:{gate.decision.value}")

    reason_counts: Counter[str] = Counter()
    accepted: list[dict[str, Any]] = []
    label_counts: Counter[str] = Counter()
    total = len(records)

    for raw_record in records:
        problems = validate_baseline_record(raw_record)
        if problems:
            for problem in problems:
                reason_counts[problem] += 1
            continue
        assert isinstance(raw_record, dict)
        try:
            cleaned = copy.deepcopy(raw_record)
            cleaned["title"] = scrub(raw_record["title"], pattern_set)
            cleaned["text"] = scrub(raw_record["text"], pattern_set)
        except ScrubFailedError:
            reason_counts["SCRUB_FAILED"] += 1
            continue
        # Post-scrub invariants: labels/scope/publishedAt/sourceId are
        # never altered by cleaning.
        if (
            cleaned["label"] != raw_record["label"]
            or cleaned["labelScope"] != raw_record["labelScope"]
            or cleaned["publishedAt"] != raw_record["publishedAt"]
            or cleaned["sourceId"] != raw_record["sourceId"]
        ):
            reason_counts["BASELINE_IMMUTABLE_FIELD_ALTERED"] += 1
            continue
        accepted.append(cleaned)
        label_counts[cleaned["label"]] += 1

    if _needs_refresh:
        if not accepted:
            # No record reached successful scrub (empty batch, every
            # record rejected before scrub, or every scrub failed):
            # there is no actual scrub evidence to refresh from, so
            # no ACCEPTED decision or receipt may be issued.
            raise BaselineCleaningError("SOURCE_NOT_ELIGIBLE:DEFERRED")
        decision_record["scrubStatus"] = {
            "result": "passed",
            "patternsVersion": pattern_set.version,
        }
        gate = evaluate(decision_record, pattern_set.version)
        if gate.decision is not Decision.ACCEPTED or not gate.build_eligible:
            raise BaselineCleaningError(f"SOURCE_NOT_ELIGIBLE:{gate.decision.value}")

    quality = build_evidence(
        "baseline-quality-report",
        "ok" if accepted and len(accepted) == total else "partial",
        purpose=BASELINE_PURPOSE,
        inputCount=total,
        acceptedCount=len(accepted),
        rejectedCount=total - len(accepted),
        rejectionReasons=dict(sorted(reason_counts.items())),
        labelCounts=dict(sorted(label_counts.items())),
        sourceDecision=gate.decision.value,
        patternsVersion=pattern_set.version,
        registrySchemaVersion=REGISTRY_SCHEMA_VERSION,
        cleaningPipelineVersion=CLEANING_PIPELINE_VERSION,
    )
    lineage = build_evidence(
        "baseline-processing-lineage",
        "ok",
        purpose=BASELINE_PURPOSE,
        sourceId=source_record["sourceId"],
        sourceVersion=source_record["version"],
        schemaVersion=REGISTRY_SCHEMA_VERSION,
        patternsVersion=pattern_set.version,
        cleaningPipelineVersion=CLEANING_PIPELINE_VERSION,
        sourceDecision=gate.decision.value,
        acceptedCount=len(accepted),
        rejectedCount=total - len(accepted),
    )
    return BaselineResult(
        purpose=BASELINE_PURPOSE,
        source_id=source_record["sourceId"],
        source_version=source_record["version"],
        source_decision=gate.decision.value,
        patterns_version=pattern_set.version,
        cleaning_pipeline_version=CLEANING_PIPELINE_VERSION,
        records=accepted,
        quality_report=quality,
        lineage=lineage,
        _producer_token=_BASELINE_PRODUCER_TOKEN,
    )


__all__ = [
    "BASELINE_FIELDS",
    "BASELINE_LABELS",
    "BASELINE_LABEL_SCOPE",
    "BASELINE_PURPOSE",
    "BaselineCleaningError",
    "BaselineResult",
    "clean_baseline_records",
    "validate_baseline_record",
]
