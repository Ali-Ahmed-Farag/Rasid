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
from typing import Any

_SHA256_RE = re.compile(r"[0-9a-f]{64}")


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


__all__ = [
    "ApprovalBindingError",
    "canonical_report_bytes",
    "canonical_report_digest",
    "verify_approval_binding",
]
