"""Approved calibration report integrity binding for DE-T-032 (F-02).

A calibration report is untrusted JSON until it is bound to a **trusted
expected SHA-256 digest supplied from outside the report** (owner-approved
pinned artifact reference / CI configuration). This module never derives the
expected digest from the report being verified and does not choose a storage
location, signing key, or approval identity. Those governance decisions remain
with the owner.

The canonical digest is computed over a deterministic JSON serialization of
the parsed report object, so insignificant whitespace/formatting changes do
not invalidate an approval while any field modification does.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_SHA256_RE = re.compile(r"[0-9a-f]{64}")
CANONICALIZATION_VERSION = "duplicates.approval.canonical_report_bytes:v1"
DIGEST_ALGORITHM = "SHA-256"
_PIN_KEYS = frozenset(
    {
        "contract",
        "version",
        "status",
        "approvalState",
        "canonicalization",
        "digestAlgorithm",
        "expectedReportDigest",
        "sampleId",
        "sampleVersion",
        "modelIdentity",
        "approvedBy",
        "approvalReference",
        "notes",
    }
)


class ApprovalBindingError(ValueError):
    """Approved calibration report integrity binding failed."""


def canonical_report_bytes(report: Any) -> bytes:
    """Return canonical UTF-8 bytes for a JSON-serializable report object."""

    try:
        return json.dumps(
            report,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError):
        raise ApprovalBindingError("CALIBRATION_REPORT_NOT_SERIALIZABLE") from None


def canonical_report_digest(report: Any) -> str:
    """Compute the SHA-256 digest of the canonical report bytes."""

    return hashlib.sha256(canonical_report_bytes(report)).hexdigest()


def verify_approval_binding(
    report: Any,
    expected_sha256: object,
    *,
    reason_prefix: str = "CALIBRATION_APPROVAL_DIGEST",
) -> dict[str, Any]:
    """Verify the report against a trusted externally supplied expected digest."""

    if expected_sha256 is None or expected_sha256 == "":
        raise ApprovalBindingError(f"{reason_prefix}_MISSING")
    if type(expected_sha256) is not str or _SHA256_RE.fullmatch(expected_sha256) is None:
        raise ApprovalBindingError(f"{reason_prefix}_INVALID")
    actual = canonical_report_digest(report)
    if actual != expected_sha256:
        raise ApprovalBindingError(f"{reason_prefix}_MISMATCH")
    return {
        "action": "verify-approval-binding",
        "status": "ok",
        "reportDigest": actual,
    }


@dataclass(frozen=True)
class ApprovalPin:
    """Tracked, owner-approved calibration report pin (never derived from the report)."""

    source: str
    status: str
    approval_state: str
    expected_report_digest: str
    sample_id: str
    sample_version: str
    model_identity: dict[str, str] | None


def default_approval_pin_path() -> Path:
    """Return the canonical DE-owned, Git-tracked approval pin path."""

    return (
        Path(__file__).resolve().parent.parent
        / "contracts"
        / "calibration"
        / "approved-calibration.json"
    )


def load_approval_pin(path: str | Path | None = None) -> ApprovalPin:
    """Load and strictly validate the tracked approval pin."""

    pin_path = Path(path) if path is not None else default_approval_pin_path()
    try:
        raw = pin_path.read_bytes()
    except OSError:
        raise ApprovalBindingError("APPROVAL_PIN_UNREADABLE") from None
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ApprovalBindingError("APPROVAL_PIN_INVALID_JSON") from None
    if type(doc) is not dict or set(doc) != _PIN_KEYS:
        raise ApprovalBindingError("APPROVAL_PIN_SHAPE_INVALID")
    if doc["contract"] != "de-calibration-approval-pin" or doc["version"] != 1:
        raise ApprovalBindingError("APPROVAL_PIN_SHAPE_INVALID")
    if doc["canonicalization"] != CANONICALIZATION_VERSION:
        raise ApprovalBindingError("APPROVAL_PIN_CANONICALIZATION_INVALID")
    if doc["digestAlgorithm"] != DIGEST_ALGORITHM:
        raise ApprovalBindingError("APPROVAL_PIN_DIGEST_ALGORITHM_INVALID")
    for key in ("status", "approvalState"):
        if type(doc[key]) is not str or not doc[key].strip():
            raise ApprovalBindingError("APPROVAL_PIN_SHAPE_INVALID")
    if doc["status"] != "APPROVED" or doc["approvalState"] != "APPROVED":
        raise ApprovalBindingError("APPROVAL_PIN_PENDING")
    digest = doc["expectedReportDigest"]
    if digest is None or digest == "":
        raise ApprovalBindingError("APPROVAL_PIN_DIGEST_MISSING")
    if type(digest) is not str or _SHA256_RE.fullmatch(digest) is None:
        raise ApprovalBindingError("APPROVAL_PIN_DIGEST_INVALID")
    for key in ("sampleId", "sampleVersion", "approvedBy", "approvalReference"):
        if type(doc[key]) is not str or not doc[key].strip():
            raise ApprovalBindingError("APPROVAL_PIN_METADATA_MISSING")
    model_identity = doc["modelIdentity"]
    if model_identity is not None:
        if (
            type(model_identity) is not dict
            or set(model_identity) != {"modelId", "revision"}
            or any(type(v) is not str or not v.strip() for v in model_identity.values())
        ):
            raise ApprovalBindingError("APPROVAL_PIN_MODEL_IDENTITY_INVALID")
    return ApprovalPin(
        source=str(pin_path),
        status=doc["status"],
        approval_state=doc["approvalState"],
        expected_report_digest=digest,
        sample_id=doc["sampleId"],
        sample_version=doc["sampleVersion"],
        model_identity=model_identity,
    )


def require_trusted_approval(
    report: Any,
    *,
    pin_path: str | Path | None = None,
    model_identity: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Verify a report against the tracked, owner-approved calibration pin."""

    pin = load_approval_pin(pin_path)
    if model_identity is not None and pin.model_identity != model_identity:
        raise ApprovalBindingError("APPROVAL_PIN_MODEL_IDENTITY_MISMATCH")
    evidence = verify_approval_binding(report, pin.expected_report_digest)
    evidence["sampleId"] = pin.sample_id
    evidence["sampleVersion"] = pin.sample_version
    evidence["pinSource"] = pin.source
    return evidence


__all__ = [
    "CANONICALIZATION_VERSION",
    "DIGEST_ALGORITHM",
    "ApprovalBindingError",
    "ApprovalPin",
    "canonical_report_bytes",
    "canonical_report_digest",
    "default_approval_pin_path",
    "load_approval_pin",
    "require_trusted_approval",
    "verify_approval_binding",
]
