"""Local manifest creation and immutable copy helpers for DE-T-031.

These helpers operate only on explicit caller-supplied paths and the
provisional local manifest shape in :mod:`pipelines.manifests`. They do not
choose host mounts, backup destinations, encryption keys, retention, or Test
Set locations, and they do not claim an approved external restore.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from .manifests import (
    EVIDENCE_KEYS,
    SHA256_RE,
    VERSION_RE,
    ManifestVerificationError,
    hash_directory,
    load_manifest,
    validate_manifest_doc,
    verify_hash_parity,
)
from .runlog import build_evidence


class ManifestToolkitError(ValueError):
    """A manifest/copy input is missing or invalid."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def build_manifest(
    *,
    purpose: str,
    dataset_version: str,
    evidence: Mapping[str, str],
    data_root: str | Path,
    leakage_report_digest: str,
) -> dict[str, Any]:
    """Build and validate a local manifest from an explicit data root."""

    if type(purpose) is not str or type(dataset_version) is not str:
        raise ManifestToolkitError("MANIFEST_ARGUMENT_INVALID")
    if type(evidence) is not dict or set(evidence) != EVIDENCE_KEYS:
        raise ManifestToolkitError("MANIFEST_EVIDENCE_INVALID")
    if type(leakage_report_digest) is not str or SHA256_RE.fullmatch(leakage_report_digest) is None:
        raise ManifestVerificationError("LEAKAGE_DIGEST_MISSING")
    if VERSION_RE.fullmatch(dataset_version) is None:
        raise ManifestToolkitError("MANIFEST_VERSION_INVALID")

    files = hash_directory(data_root)
    doc = {
        "purpose": purpose,
        "datasetVersion": dataset_version,
        "evidence": dict(evidence),
        "files": files,
        "leakageReportDigest": leakage_report_digest,
    }
    validate_manifest_doc(doc)
    return doc


def write_manifest(
    doc: Mapping[str, Any],
    path: str | Path,
    *,
    known_manifest_paths: Sequence[str | Path] = (),
) -> dict[str, Any]:
    """Validate version immutability and write a manifest to an explicit path."""

    manifest = validate_manifest_doc(dict(doc))
    target = Path(path)
    if target.exists():
        raise ManifestToolkitError("MANIFEST_TARGET_EXISTS")
    if known_manifest_paths:
        for known in known_manifest_paths:
            existing = validate_manifest_doc(
                json.loads(Path(known).read_text(encoding="utf-8"))
            )
            if (existing.purpose, existing.dataset_version) == (
                manifest.purpose,
                manifest.dataset_version,
            ):
                if _canonical_doc(existing) != _canonical_doc(manifest):
                    raise ManifestVerificationError("VERSION_OVERWRITE", path=str(target))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest_doc_from(manifest), indent=4) + "\n", encoding="utf-8")
    return build_evidence(
        "write-manifest",
        "ok",
        mode="version-immutability",
        manifestCount=1,
        versions=[f"{manifest.purpose}:{manifest.dataset_version}"],
    )


def manifest_doc_from(manifest) -> dict[str, Any]:
    """Return the canonical JSON document for a validated Manifest."""

    return {
        "purpose": manifest.purpose,
        "datasetVersion": manifest.dataset_version,
        "evidence": dict(manifest.evidence),
        "files": dict(manifest.files),
        "leakageReportDigest": manifest.leakage_report_digest,
    }


def _canonical_doc(manifest) -> dict[str, Any]:
    return manifest_doc_from(manifest)


def copy_version(
    *,
    manifest_path: str | Path,
    source_root: str | Path,
    target_root: str | Path,
) -> dict[str, Any]:
    """Create an immutable local copy and verify SHA-256 parity with the manifest.

    Fails if the target root already contains any file. No encryption, backup
    destination, or restore acceptance is claimed.
    """

    manifest = load_manifest(manifest_path)
    source = Path(source_root)
    target = Path(target_root)
    if not source.is_dir():
        raise ManifestVerificationError("DATA_ROOT_UNREADABLE", path=manifest.source)
    if target.exists():
        if not target.is_dir() or any(target.iterdir()):
            raise ManifestToolkitError("TARGET_NOT_EMPTY")

    verify_hash_parity(manifest, source)
    target.mkdir(parents=True, exist_ok=True)
    for relative in sorted(manifest.files):
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((source / relative).read_bytes())

    verify_hash_parity(manifest, target, reason_prefix="COPY")
    return build_evidence(
        "copy-version",
        "ok",
        mode="hash-parity-only",
        fileCount=len(manifest.files),
        versions=[f"{manifest.purpose}:{manifest.dataset_version}"],
        productionBackupAccepted=False,
    )
