"""Provisional local manifest verification for DE-T-070 / DE-T-031.

The shared manifest serialization is NOT approved yet (TD-AI-02 and the
DE-T-031 "documented local serialization" are pending). This module
therefore defines a strict **local** JSON object shape used by the
`verify-manifests` CLI; it is a DE-local working contract, not a shared
approved wire format, and it must be reconciled when the layout/manifest
serialization is decided.

Local manifest shape (exact keys):
    {
      "purpose": "kb" | "baseline" | "prompt_examples" | "test_open" | "test_egy",
      "datasetVersion": "[A-Za-z0-9._-]{1,64}",
      "evidence": {
        "source": "<non-empty evidence reference/version>",
        "schema": "<non-empty evidence reference/version>",
        "processing": "<non-empty evidence reference/version>",
        "config": "<non-empty evidence reference/version>"
      },
      "files": { "<relative path>": "<64 lowercase hex sha256>", ... },
      "leakageReportDigest": "<64 lowercase hex sha256>"
    }

`verify_manifests(..., manifests_only=True)` performs the CI checks listed
in DE-FR-006/C-DE-08:
- manifest structure,
- version immutability (a purpose+version identity cannot repeat),
- no SHA-256 hash duplication across manifests (and within one manifest),
- presence of a valid leakage-report digest.
It reads only the supplied manifest files: no data files, no network.

`verify_manifest_data` recomputes SHA-256 for every manifest file under an
explicit data root and fails on missing, extra, or mismatched files. Content
overlap evidence comes from the DE-T-032 engine and calibration framework;
without an approved final calibration report it fails closed rather than
reporting a false pass.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Sequence

from .runlog import build_evidence

_VERSION_RE = re.compile(r"[A-Za-z0-9._-]{1,64}")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_PURPOSES = frozenset(
    {"kb", "baseline", "prompt_examples", "test_open", "test_egy"}
)
_MANIFEST_KEYS = frozenset(
    {"purpose", "datasetVersion", "evidence", "files", "leakageReportDigest"}
)
_EVIDENCE_KEYS = frozenset({"source", "schema", "processing", "config"})
EVIDENCE_KEYS = _EVIDENCE_KEYS
SHA256_RE = _SHA256_RE
VERSION_RE = _VERSION_RE


class ManifestError(ValueError):
    """A manifest file is unreadable or violates the local shape."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class ManifestVerificationError(ValueError):
    """Manifest or data verification failed with a stable reason code."""

    def __init__(self, reason: str, *, path: str | None = None) -> None:
        self.reason = reason
        self.path = path
        super().__init__(reason)


@dataclass(frozen=True)
class Manifest:
    source: str
    purpose: str
    dataset_version: str
    evidence: dict[str, str]
    files: dict[str, str]
    leakage_report_digest: str


def validate_relative_path(value: object) -> str:
    if not isinstance(value, str) or not value:
        raise ManifestError("MANIFEST_FILE_PATH_INVALID")
    if "\\" in value or value.startswith("/") or ":" in value:
        raise ManifestError("MANIFEST_FILE_PATH_INVALID")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise ManifestError("MANIFEST_FILE_PATH_INVALID")
    return value


def validate_manifest_doc(doc: object) -> Manifest:
    """Validate an in-memory manifest document using the local shape."""

    if type(doc) is not dict or set(doc) != _MANIFEST_KEYS:
        raise ManifestError("MANIFEST_SHAPE_INVALID")

    purpose = doc["purpose"]
    if type(purpose) is not str or purpose not in _PURPOSES:
        raise ManifestError("MANIFEST_PURPOSE_INVALID")

    version = doc["datasetVersion"]
    if type(version) is not str or _VERSION_RE.fullmatch(version) is None:
        raise ManifestError("MANIFEST_VERSION_INVALID")

    evidence = doc["evidence"]
    if type(evidence) is not dict or set(evidence) != _EVIDENCE_KEYS:
        raise ManifestError("MANIFEST_EVIDENCE_INVALID")
    for key, value in evidence.items():
        if type(value) is not str or not value.strip():
            raise ManifestError("MANIFEST_EVIDENCE_INVALID")

    files = doc["files"]
    if type(files) is not dict or not files:
        raise ManifestError("MANIFEST_FILES_INVALID")
    validated_files: dict[str, str] = {}
    for name, digest in files.items():
        validate_relative_path(name)
        if type(digest) is not str or _SHA256_RE.fullmatch(digest) is None:
            raise ManifestError("MANIFEST_FILE_HASH_INVALID")
        if name in validated_files:
            raise ManifestError("MANIFEST_FILES_INVALID")
        validated_files[name] = digest
    if len(set(validated_files.values())) != len(validated_files):
        raise ManifestVerificationError("DUPLICATE_FILE_HASH")

    leakage = doc["leakageReportDigest"]
    if type(leakage) is not str or _SHA256_RE.fullmatch(leakage) is None:
        raise ManifestVerificationError("LEAKAGE_DIGEST_MISSING")

    return Manifest(
        source="<memory>",
        purpose=purpose,
        dataset_version=version,
        evidence=dict(evidence),
        files=validated_files,
        leakage_report_digest=leakage,
    )


def load_manifest(path: str | Path) -> Manifest:
    """Load and strictly validate one local manifest JSON file."""

    manifest_path = Path(path)
    try:
        raw = manifest_path.read_bytes()
    except OSError:
        raise ManifestError("MANIFEST_UNREADABLE") from None
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ManifestError("MANIFEST_INVALID_JSON") from None
    try:
        manifest = validate_manifest_doc(doc)
    except ManifestVerificationError as exc:
        raise ManifestVerificationError(exc.reason, path=str(manifest_path)) from None
    return Manifest(
        source=str(manifest_path),
        purpose=manifest.purpose,
        dataset_version=manifest.dataset_version,
        evidence=manifest.evidence,
        files=manifest.files,
        leakage_report_digest=manifest.leakage_report_digest,
    )


def verify_manifests(
    paths: Sequence[str | Path],
    *,
    manifests_only: bool = True,
) -> dict[str, Any]:
    """Verify local manifests and return content-free evidence.

    Only ``manifests_only=True`` is supported here; it performs structural,
    immutability, hash-uniqueness, and leakage-digest checks without reading
    data or network.
    """

    if manifests_only is not True:
        raise ManifestVerificationError("MANIFESTS_ONLY_MODE_REQUIRED")
    if not paths:
        raise ManifestVerificationError("NO_MANIFESTS_PROVIDED")

    manifests = [load_manifest(path) for path in paths]

    identities: dict[tuple[str, str], str] = {}
    hash_owners: dict[str, str] = {}
    for manifest in manifests:
        identity = (manifest.purpose, manifest.dataset_version)
        if identity in identities:
            raise ManifestVerificationError(
                "VERSION_DUPLICATE",
                path=manifest.source,
            )
        identities[identity] = manifest.source
        for name, digest in manifest.files.items():
            if digest in hash_owners:
                raise ManifestVerificationError(
                    "DUPLICATE_FILE_HASH",
                    path=manifest.source,
                )
            hash_owners[digest] = f"{manifest.source}:{name}"

    return build_evidence(
        "verify-manifests",
        "ok",
        mode="manifests-only",
        manifestCount=len(manifests),
        fileCount=sum(len(manifest.files) for manifest in manifests),
        leakageDigestCount=len(manifests),
        versions=[f"{manifest.purpose}:{manifest.dataset_version}" for manifest in manifests],
    )


def _canonical_doc(manifest: Manifest) -> dict[str, Any]:
    return {
        "purpose": manifest.purpose,
        "datasetVersion": manifest.dataset_version,
        "evidence": manifest.evidence,
        "files": manifest.files,
        "leakageReportDigest": manifest.leakage_report_digest,
    }


def verify_version_append(
    known_manifest_paths: Sequence[str | Path],
    new_manifest_path: str | Path,
) -> dict[str, Any]:
    """Reject overwriting an existing purpose+datasetVersion with different bytes.

    An identical re-submission is idempotent; a changed manifest for the same
    identity fails closed with ``VERSION_OVERWRITE``. This detects overwrite
    attempts against known manifests supplied by the caller; it does not claim
    an immutable external store exists.
    """

    candidate = load_manifest(new_manifest_path)
    identity = (candidate.purpose, candidate.dataset_version)
    for path in known_manifest_paths:
        known = load_manifest(path)
        if (known.purpose, known.dataset_version) != identity:
            continue
        if _canonical_doc(known) != _canonical_doc(candidate):
            raise ManifestVerificationError("VERSION_OVERWRITE", path=str(new_manifest_path))
    return build_evidence(
        "verify-version-append",
        "ok",
        mode="version-immutability",
        manifestCount=1,
        versions=[f"{candidate.purpose}:{candidate.dataset_version}"],
    )


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hash_directory(root: str | Path) -> dict[str, str]:
    """Compute SHA-256 for every file under an explicit root, keyed by POSIX relative path."""

    directory = Path(root)
    if not directory.is_dir():
        raise ManifestVerificationError("DATA_ROOT_UNREADABLE", path=str(directory))
    result: dict[str, str] = {}
    for candidate in sorted(directory.rglob("*")):
        if candidate.is_file():
            result[candidate.relative_to(directory).as_posix()] = _hash_file(candidate)
    return result


def verify_hash_parity(
    manifest: Manifest,
    data_root: str | Path,
    *,
    reason_prefix: str = "DATA",
) -> int:
    """Verify exact file-set and SHA-256 parity between a manifest and a data root."""

    actual = hash_directory(data_root)
    expected = manifest.files
    if set(expected) - set(actual):
        raise ManifestVerificationError(f"{reason_prefix}_FILE_MISSING", path=manifest.source)
    if set(actual) - set(expected):
        raise ManifestVerificationError(f"{reason_prefix}_FILE_UNEXPECTED", path=manifest.source)
    for relative, expected_hash in sorted(expected.items()):
        if actual[relative] != expected_hash:
            raise ManifestVerificationError(f"{reason_prefix}_HASH_MISMATCH", path=manifest.source)
    return len(expected)


def verify_manifest_data(
    manifest_path: str | Path,
    data_root: str | Path,
    *,
    overlap_report: dict[str, Any] | None = None,
    model_identity: dict[str, str] | None = None,
    expected_dimension: int | None = None,
    approval_pin_path: str | Path | None = None,
) -> dict[str, Any]:
    """Recompute hashes and require an approved final DE-T-032 calibration report.

    Fails on missing, unexpected, or mismatched files. A missing report fails
    with ``CONTENT_OVERLAP_UNVERIFIED``; a temporary, unapproved, or
    incompatible report fails with ``CALIBRATION_NOT_APPROVED``. No boolean
    bypass is accepted. ``--manifests-only`` never calls this function.
    """

    from duplicates.approval import (
        ApprovalBindingError,
        require_trusted_approval,
    )
    from duplicates.calibration import CalibrationError, require_approved_calibration

    manifest = load_manifest(manifest_path)
    file_count = verify_hash_parity(manifest, data_root)
    if overlap_report is None:
        raise ManifestVerificationError(
            "CONTENT_OVERLAP_UNVERIFIED",
            path=str(manifest_path),
        )
    try:
        require_trusted_approval(
            overlap_report,
            pin_path=approval_pin_path,
            model_identity=model_identity,
        )
        calibration_evidence = require_approved_calibration(
            overlap_report,
            model_identity=model_identity,
            expected_dimension=expected_dimension,
        )
    except (ApprovalBindingError, CalibrationError) as exc:
        reason = str(exc)
        if not reason.startswith("APPROVAL_PIN") and not reason.startswith(
            "CALIBRATION_APPROVAL_DIGEST"
        ):
            reason = "CALIBRATION_NOT_APPROVED"
        raise ManifestVerificationError(
            reason,
            path=str(manifest_path),
        ) from None

    return build_evidence(
        "verify-manifests",
        "ok",
        mode="verify-data",
        manifestCount=1,
        fileCount=file_count,
        leakageDigestPresent=True,
        calibrationSampleId=calibration_evidence["sampleId"],
        calibrationSampleVersion=calibration_evidence["sampleVersion"],
        calibrationRecall=calibration_evidence["recall"],
    )


def verify_restore(manifest_path: str | Path, restored_root: str | Path) -> dict[str, Any]:
    """Verify SHA-256 parity of a restored copy against a manifest.

    This proves hash parity for the supplied copy only. It is NOT acceptance
    of a production restore: approved external storage, encryption, and an
    actual owner-run restore remain required.
    """

    manifest = load_manifest(manifest_path)
    file_count = verify_hash_parity(manifest, restored_root, reason_prefix="RESTORE")
    return build_evidence(
        "verify-restore",
        "ok",
        mode="hash-parity-only",
        manifestCount=1,
        fileCount=file_count,
        productionRestoreAccepted=False,
    )
