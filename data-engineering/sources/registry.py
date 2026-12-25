"""Local source-registry record definition for DE-T-020 (first slice).

Field names and meanings follow Design §5 (Data Source Governance) without
changing their meaning; the names there are a proposed local registry
design, not a shared API or database schema. The seven core fields
(source/license/attribution/version/provenance/quality/status) come from
Architecture Decision 12/41 responsibilities; the remaining fields are
the Design §5 metadata elaboration.

The record distinguishes three layers:
- source data: sourceId, sourceName, sourceUrl, version, language,
  collectionDate;
- verification evidence: license, attribution, provenance, quality,
  scrubStatus, approvalEvidence;
- acceptance state: status (stored value; the gate never trusts it).

`scrubStatus` records the shared-scrub result together with the
`patternsVersion` used. The current version is read from the existing
PII contract (`contracts/pii/patterns.json`, key `version`) by
`load_current_patterns_version`; no version value is assumed here.
"""

from __future__ import annotations

import json
import re
from datetime import date
from enum import Enum
from pathlib import Path

# Version of the registry definition/structure as a whole (see design §5
# for the MAJOR/MINOR/PATCH policy). This is distinct from each record's
# `version` field, which remains the candidate source's own version; no
# per-record schema-version field exists.
REGISTRY_SCHEMA_VERSION = "1.0.0"

# Design §5 registry fields, in the documented order.
SOURCE_FIELDS: tuple[str, ...] = (
    "sourceId",
    "sourceName",
    "sourceUrl",
    "license",
    "attribution",
    "version",
    "provenance",
    "language",
    "quality",
    "collectionDate",
    "status",
    "approvalEvidence",
    "scrubStatus",
)

FIELD_MEANINGS: dict[str, str] = {
    "sourceId": "stable local identity of the candidate source",
    "sourceName": "display name of the candidate source",
    "sourceUrl": "location of the candidate source",
    "license": "evidence: licence name, whether it allows the intended use, evidence reference",
    "attribution": "evidence: whether attribution is required and whether it is satisfied",
    "version": "candidate source version under review",
    "provenance": "evidence: documented origin chain and human-Arabic origin claim",
    "language": "language of the source text ('ar' required for acceptance)",
    "quality": "evidence: quality assessed for the intended purpose, and suitability",
    "collectionDate": "ISO date (YYYY-MM-DD) the candidate was collected/identified",
    "status": "stored acceptance state (never trusted by the gate)",
    "approvalEvidence": "reference to the approval evidence for acceptance",
    "scrubStatus": "evidence: shared-scrub result and patternsVersion used",
}

_LICENSE_KEYS = frozenset({"name", "allowsUse", "evidenceRef"})
_ATTRIBUTION_KEYS = frozenset({"required", "satisfied", "evidenceRef"})
_PROVENANCE_KEYS = frozenset({"documented", "origin", "evidenceRef"})
_QUALITY_KEYS = frozenset({"assessed", "suitable", "evidenceRef"})
_SCRUB_KEYS = frozenset({"result", "patternsVersion"})

# Strict calendar-date shape; validity of the date itself is checked after.
_DATE_FORMAT_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


class RecordStatus(str, Enum):
    """Stored acceptance state recorded on a source record."""

    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    DEFERRED = "DEFERRED"


class ScrubResult(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    NOT_RUN = "not_run"


class Origin(str, Enum):
    """Declared text origin claimed by the provenance evidence."""

    HUMAN_ARABIC_ORIGINAL = "human_arabic_original"
    MACHINE_TRANSLATED = "machine_translated"
    LLM_GENERATED = "llm_generated"
    OTHER = "other"
    UNKNOWN = "unknown"


RECORD_STATUSES = frozenset(s.value for s in RecordStatus)
SCRUB_RESULTS = frozenset(s.value for s in ScrubResult)
ORIGINS = frozenset(s.value for s in Origin)


class RegistryError(Exception):
    """The PII contract version could not be read or validated."""


def default_patterns_path() -> Path:
    """Path of the existing shared PII patterns contract (DE-T-050)."""
    return Path(__file__).resolve().parent.parent / "contracts" / "pii" / "patterns.json"


def load_current_patterns_version(path: str | Path | None = None) -> str:
    """Read the current shared `patternsVersion` from patterns.json.

    The version is taken from the contract file's `version` key (the same
    value `pii.loader.load_patterns` exposes as `PatternSet.version`);
    nothing is assumed or hard-coded here.
    """
    p = Path(path) if path is not None else default_patterns_path()
    try:
        raw = p.read_bytes()
    except OSError as exc:
        raise RegistryError(f"patterns contract unreadable: {p} ({exc.strerror})") from None
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RegistryError(f"patterns contract is not valid UTF-8 JSON: {p}") from None
    if not isinstance(doc, dict):
        raise RegistryError(f"patterns contract: expected an object: {p}")
    version = doc.get("version")
    if not isinstance(version, str) or not version.strip():
        raise RegistryError(f"patterns contract: version must be a non-empty string: {p}")
    return version


def _is_bool_or_none(value: object) -> bool:
    return value is None or type(value) is bool


def _is_str_or_none(value: object) -> bool:
    return value is None or isinstance(value, str)


def _non_empty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _string_keys(mapping: dict, label: str, errors: list[str]) -> frozenset[str]:
    """Return the string keys of `mapping`, reporting any non-string keys.

    Dict keys are not assumed to be strings: non-string keys are reported
    as validation errors (fail-closed) instead of crashing sorted()
    comparisons between incompatible key types.
    """
    string_keys: set[str] = set()
    for key in mapping:
        if isinstance(key, str):
            string_keys.add(key)
        else:
            errors.append(f"{label}: non-string key: {key!r}")
    return frozenset(string_keys)


def _check_subobject(
    record: dict, field: str, keys: frozenset[str], errors: list[str]
) -> dict | None:
    value = record.get(field)
    if value is None and field not in record:
        return None  # missing key already reported at top level
    if not isinstance(value, dict):
        errors.append(f"{field}: expected an object")
        return None
    got = _string_keys(value, field, errors)
    missing = sorted(keys - got)
    unknown = sorted(got - keys)
    if missing:
        errors.append(f"{field}: missing key(s): {', '.join(missing)}")
    if unknown:
        errors.append(f"{field}: unknown key(s): {', '.join(unknown)}")
    return value


def validate_record(record: object) -> tuple[str, ...]:
    """Validate the registry record shape; return error messages (empty = valid).

    This checks structure and value domains only. Whether the evidence is
    sufficient for acceptance is the gate's job (see gate.py); a structurally
    valid record with missing evidence is deferred by the gate, not here.
    """
    errors: list[str] = []
    if not isinstance(record, dict):
        return ("record: expected an object",)
    got = _string_keys(record, "record", errors)
    expected = frozenset(SOURCE_FIELDS)
    missing = sorted(expected - got)
    unknown = sorted(got - expected)
    if missing:
        errors.append(f"record: missing field(s): {', '.join(missing)}")
    if unknown:
        errors.append(f"record: unknown field(s): {', '.join(unknown)}")

    for field in ("sourceId", "sourceName", "sourceUrl", "version"):
        if field in record and not _non_empty_str(record[field]):
            errors.append(f"{field}: must be a non-empty string")

    if "language" in record and not _is_str_or_none(record["language"]):
        errors.append("language: must be a string or null")

    if "collectionDate" in record:
        value = record["collectionDate"]
        if value is not None:
            # Strict YYYY-MM-DD shape first (fromisoformat alone accepts
            # other ISO forms on newer Pythons), then calendar validity.
            valid = False
            if isinstance(value, str) and _DATE_FORMAT_RE.fullmatch(value):
                try:
                    date.fromisoformat(value)
                    valid = True
                except ValueError:
                    valid = False
            if not valid:
                errors.append("collectionDate: must be an ISO date (YYYY-MM-DD) or null")

    if "status" in record:
        status_value = record["status"]
        if not isinstance(status_value, str) or status_value not in RECORD_STATUSES:
            errors.append(f"status: must be one of {sorted(RECORD_STATUSES)}")

    if "approvalEvidence" in record and not _is_str_or_none(record["approvalEvidence"]):
        errors.append("approvalEvidence: must be a string or null")

    lic = _check_subobject(record, "license", _LICENSE_KEYS, errors)
    if lic is not None:
        if "name" in lic and not _is_str_or_none(lic["name"]):
            errors.append("license.name: must be a string or null")
        if "allowsUse" in lic and not _is_bool_or_none(lic["allowsUse"]):
            errors.append("license.allowsUse: must be true, false, or null")
        if "evidenceRef" in lic and not _is_str_or_none(lic["evidenceRef"]):
            errors.append("license.evidenceRef: must be a string or null")

    att = _check_subobject(record, "attribution", _ATTRIBUTION_KEYS, errors)
    if att is not None:
        for key in ("required", "satisfied"):
            if key in att and not _is_bool_or_none(att[key]):
                errors.append(f"attribution.{key}: must be true, false, or null")
        if "evidenceRef" in att and not _is_str_or_none(att["evidenceRef"]):
            errors.append("attribution.evidenceRef: must be a string or null")

    prov = _check_subobject(record, "provenance", _PROVENANCE_KEYS, errors)
    if prov is not None:
        if "documented" in prov and not _is_bool_or_none(prov["documented"]):
            errors.append("provenance.documented: must be true, false, or null")
        if "origin" in prov and prov["origin"] is not None:
            origin_value = prov["origin"]
            if not isinstance(origin_value, str) or origin_value not in ORIGINS:
                errors.append(f"provenance.origin: must be one of {sorted(ORIGINS)} or null")
        if "evidenceRef" in prov and not _is_str_or_none(prov["evidenceRef"]):
            errors.append("provenance.evidenceRef: must be a string or null")

    qual = _check_subobject(record, "quality", _QUALITY_KEYS, errors)
    if qual is not None:
        if "assessed" in qual and type(qual["assessed"]) is not bool:
            errors.append("quality.assessed: must be true or false")
        if "suitable" in qual and not _is_bool_or_none(qual["suitable"]):
            errors.append("quality.suitable: must be true, false, or null")
        if "evidenceRef" in qual and not _is_str_or_none(qual["evidenceRef"]):
            errors.append("quality.evidenceRef: must be a string or null")

    scrub = _check_subobject(record, "scrubStatus", _SCRUB_KEYS, errors)
    if scrub is not None:
        if scrub.get("result") is not None:
            result_value = scrub.get("result")
            if not isinstance(result_value, str) or result_value not in SCRUB_RESULTS:
                errors.append(f"scrubStatus.result: must be one of {sorted(SCRUB_RESULTS)} or null")
        if "patternsVersion" in scrub and not _is_str_or_none(scrub["patternsVersion"]):
            errors.append("scrubStatus.patternsVersion: must be a string or null")

    return tuple(errors)
