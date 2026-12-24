"""Pure acceptance gate for DE-T-020 (first slice). No I/O, no network.

Trust boundary: this gate checks only that the submitted evidence and
claims are complete and well-formed under the local rules below. It does
NOT verify the underlying licence or provenance documents, whether
evidence references resolve, or the reality of any claim. Verifying the
actual licence/provenance evidence is the responsibility of DE-T-021 and
human review; `ACCEPTED` here therefore never means a real source has
been verified or licence-approved.

A source may be ACCEPTED only when evidence is submitted for all five
Decision-41 conditions: (1) original human-written Arabic (not
machine-translated or LLM-generated), (2) a licence permitting the
intended use with attribution requirements satisfied, (3) documented
provenance, (4) successful shared scrub with the current patterns
version, and (5) quality suitable for the intended purpose. Approval
evidence must also be present.

Fail-closed semantics:
- ACCEPTED: every condition's evidence is complete as submitted; only
  this decision is build-eligible (within this local gate only).
- REJECTED: explicit evidence of unfitness (translated/generated origin,
  licence prohibiting use, unsatisfied required attribution, failed scrub,
  unsuitable quality, non-Arabic language).
- DEFERRED: a condition is unproven (missing evidence or unverified state).

Every decision carries machine-readable reason codes. The stored record
`status` is never trusted: the gate recomputes eligibility from evidence.
No current build is modified by this module; `build_eligible` is the
explicit exclusion property callers must honour.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .registry import Origin, ScrubResult, validate_record


class Decision(str, Enum):
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    DEFERRED = "DEFERRED"


# Reason codes (stable, testable). Grouping by severity is internal.
SCHEMA_INVALID = "SCHEMA_INVALID"
ORIGIN_MACHINE_TRANSLATED = "ORIGIN_MACHINE_TRANSLATED"
ORIGIN_LLM_GENERATED = "ORIGIN_LLM_GENERATED"
ORIGIN_NOT_VERIFIED = "ORIGIN_NOT_VERIFIED"
LANGUAGE_NOT_VERIFIED = "LANGUAGE_NOT_VERIFIED"
LANGUAGE_NOT_ARABIC = "LANGUAGE_NOT_ARABIC"
LICENSE_EVIDENCE_MISSING = "LICENSE_EVIDENCE_MISSING"
LICENSE_NAME_MISSING = "LICENSE_NAME_MISSING"
LICENSE_PROHIBITS_USE = "LICENSE_PROHIBITS_USE"
ATTRIBUTION_EVIDENCE_MISSING = "ATTRIBUTION_EVIDENCE_MISSING"
ATTRIBUTION_NOT_SATISFIED = "ATTRIBUTION_NOT_SATISFIED"
PROVENANCE_NOT_DOCUMENTED = "PROVENANCE_NOT_DOCUMENTED"
PROVENANCE_EVIDENCE_MISSING = "PROVENANCE_EVIDENCE_MISSING"
COLLECTION_DATE_MISSING = "COLLECTION_DATE_MISSING"
APPROVAL_EVIDENCE_MISSING = "APPROVAL_EVIDENCE_MISSING"
SCRUB_NOT_RUN = "SCRUB_NOT_RUN"
SCRUB_FAILED = "SCRUB_FAILED"
SCRUB_VERSION_MISSING = "SCRUB_VERSION_MISSING"
SCRUB_VERSION_MISMATCH = "SCRUB_VERSION_MISMATCH"
QUALITY_NOT_ASSESSED = "QUALITY_NOT_ASSESSED"
QUALITY_EVIDENCE_MISSING = "QUALITY_EVIDENCE_MISSING"
QUALITY_UNSUITABLE = "QUALITY_UNSUITABLE"


@dataclass(frozen=True)
class GateDecision:
    decision: Decision
    reasons: tuple[str, ...]
    build_eligible: bool
    schema_errors: tuple[str, ...] = ()


def _non_empty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def evaluate(record: object, current_patterns_version: str) -> GateDecision:
    """Evaluate one registry record. Pure: depends only on its arguments.

    `current_patterns_version` must be supplied by the caller from the
    shared PII contract (see registry.load_current_patterns_version);
    the gate itself performs no file I/O.
    """
    schema_errors = validate_record(record)
    if schema_errors:
        return GateDecision(
            decision=Decision.DEFERRED,
            reasons=(SCHEMA_INVALID,),
            build_eligible=False,
            schema_errors=schema_errors,
        )
    assert isinstance(record, dict)

    rejected: list[str] = []
    deferred: list[str] = []

    # Condition 1: original human-written Arabic.
    provenance = record["provenance"]
    origin = provenance["origin"]
    if origin == Origin.MACHINE_TRANSLATED.value:
        rejected.append(ORIGIN_MACHINE_TRANSLATED)
    elif origin == Origin.LLM_GENERATED.value:
        rejected.append(ORIGIN_LLM_GENERATED)
    elif origin != Origin.HUMAN_ARABIC_ORIGINAL.value:
        deferred.append(ORIGIN_NOT_VERIFIED)
    language = record["language"]
    if language is None or (isinstance(language, str) and not language.strip()):
        deferred.append(LANGUAGE_NOT_VERIFIED)
    elif language != "ar":
        rejected.append(LANGUAGE_NOT_ARABIC)

    # Condition 2: licence permits the use; attribution satisfied.
    lic = record["license"]
    if lic["allowsUse"] is None:
        deferred.append(LICENSE_EVIDENCE_MISSING)
    elif lic["allowsUse"] is False:
        rejected.append(LICENSE_PROHIBITS_USE)
    else:
        if not _non_empty(lic["name"]):
            deferred.append(LICENSE_NAME_MISSING)
        if not _non_empty(lic["evidenceRef"]):
            deferred.append(LICENSE_EVIDENCE_MISSING)
    att = record["attribution"]
    if att["required"] is None:
        deferred.append(ATTRIBUTION_EVIDENCE_MISSING)
    elif att["required"] is True:
        if att["satisfied"] is None:
            deferred.append(ATTRIBUTION_EVIDENCE_MISSING)
        elif att["satisfied"] is False:
            rejected.append(ATTRIBUTION_NOT_SATISFIED)
        elif not _non_empty(att["evidenceRef"]):
            deferred.append(ATTRIBUTION_EVIDENCE_MISSING)

    # Condition 3: documented provenance.
    if provenance["documented"] is not True:
        deferred.append(PROVENANCE_NOT_DOCUMENTED)
    elif not _non_empty(provenance["evidenceRef"]):
        deferred.append(PROVENANCE_EVIDENCE_MISSING)

    # Condition 4: shared scrub passed with the current patterns version.
    scrub = record["scrubStatus"]
    if scrub["result"] == ScrubResult.FAILED.value:
        rejected.append(SCRUB_FAILED)
    elif scrub["result"] != ScrubResult.PASSED.value:
        deferred.append(SCRUB_NOT_RUN)
    elif not _non_empty(scrub["patternsVersion"]):
        deferred.append(SCRUB_VERSION_MISSING)
    elif scrub["patternsVersion"] != current_patterns_version:
        deferred.append(SCRUB_VERSION_MISMATCH)

    # Condition 5: quality suitable for the intended purpose.
    quality = record["quality"]
    if quality["assessed"] is not True:
        deferred.append(QUALITY_NOT_ASSESSED)
    elif quality["suitable"] is None:
        deferred.append(QUALITY_EVIDENCE_MISSING)
    elif quality["suitable"] is False:
        rejected.append(QUALITY_UNSUITABLE)
    elif not _non_empty(quality["evidenceRef"]):
        deferred.append(QUALITY_EVIDENCE_MISSING)

    # Registry completeness required for any acceptance.
    if record["collectionDate"] is None:
        deferred.append(COLLECTION_DATE_MISSING)
    if not _non_empty(record["approvalEvidence"]):
        deferred.append(APPROVAL_EVIDENCE_MISSING)

    if rejected:
        decision = Decision.REJECTED
    elif deferred:
        decision = Decision.DEFERRED
    else:
        decision = Decision.ACCEPTED
    return GateDecision(
        decision=decision,
        reasons=tuple(rejected + deferred),
        build_eligible=decision is Decision.ACCEPTED,
    )
