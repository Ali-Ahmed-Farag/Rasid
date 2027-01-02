"""Trusted in-process build chain (Alternative C, DE-T-030 Subtask 5/6).

The build executes the complete chain in one process:

    committed store -> pin byte verification -> adapter (deterministic
    order) -> authoritative clean_records() -> artifact bytes -> Manifest

Origin trust comes from executing the chain, never from files: an
external ``CleaningResult``/receipt is not accepted as input (there is
no parameter for one), and neither an existing artifact nor its
``artifact-evidence.json`` sidecar is trusted as proof of origin — the
sidecar is written for inspection/review and explicitly carries
``trustAnchor: false``. The store is read only from the committed
default path by the build entry point.

Fail-closed, all-or-nothing: any pin mismatch, adapter failure, or a
single rejected record aborts the build; output is staged and renamed
into place only after every batch succeeds, so no partial artifact or
manifest is ever left eligible. No quarantine and no silent drop.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Iterator

from pipelines.manifests import _PURPOSES
from sources.adapters import AdapterError, get_adapter
from sources.registry import REGISTRY_SCHEMA_VERSION
from sources.store import (
    ARTIFACT_MODES,
    STORE_VERSION,
    SourceStoreError,
    get_approved_source,
    default_store_path,
    verify_pin_bytes,
)

from .baseline import BASELINE_PURPOSE, clean_baseline_records
from .pipeline import CLEANING_PIPELINE_VERSION, clean_records
from .receipt import CleaningResult

ARTIFACT_FILENAME = "artifact.jsonl"
EVIDENCE_FILENAME = "artifact-evidence.json"
METADATA_FILENAME = "claim-metadata.jsonl"

RECORD_CHUNK = 5000


class ArtifactBuildError(ValueError):
    """The trusted build failed closed; stable reason code only."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def _canonical_line(payload: dict) -> bytes:
    return (
        json.dumps(
            payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        )
        + "\n"
    ).encode("utf-8")


def _iter_batches(rows: Iterator[dict], size: int) -> Iterator[list[dict]]:
    batch: list[dict] = []
    for row in rows:
        if type(row) is not dict:
            raise ArtifactBuildError("ADAPTER_ROW_INVALID")
        batch.append(row)
        if len(batch) >= size:
            yield batch
            batch = []
    if batch:
        yield batch


def _clean_batch(mode: str, source_record: dict, rows: list[dict], purpose: str):
    """Run the authoritative in-process cleaner for one batch.

    ``qdrant-payload`` uses ``clean_records`` (nine-field contract);
    ``baseline-record`` uses ``clean_baseline_records``. Both enforce the
    source gate and authoritative patterns; rejected records abort the
    whole build (no partial acceptance, no quarantine).
    """

    if mode == "baseline-record":
        # Baseline records carry their own shape; no purpose is injected.
        result = clean_baseline_records(source_record, rows, purpose=purpose)
        quality = result.quality_report
        emitted = result.records
    else:
        records = [dict(row, purpose=purpose) for row in rows]
        result = clean_records(source_record, records, purpose=purpose)
        quality = result.quality_report
        emitted = result.payloads
    if (
        quality.get("acceptedCount") != len(rows)
        or quality.get("rejectedCount") != 0
        or quality.get("rejectionReasons") != {}
        or result.source_decision != "ACCEPTED"
        or result.source_id != source_record["sourceId"]
        or result.purpose != purpose
    ):
        # Rule: no record that fails validation may reach an artifact.
        raise ArtifactBuildError("BUILD_RECORD_REJECTED")
    return result, emitted


def build_cleaned_artifact(
    source_id: str,
    dataset_path: str | Path,
    out_root: str | Path,
    *,
    batch_size: int = RECORD_CHUNK,
    store_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run the full trusted chain and publish an artifact atomically.

    Returns a content-free summary. ``store_path`` is a test seam only:
    the CLI build entry point never passes it, so production builds
    always read the committed store. Artifact mode (Qdrant-shaped vs
    baseline-shaped) comes from the committed store, never from callers.
    """

    if type(batch_size) is not int or batch_size < 1:
        raise ArtifactBuildError("BUILD_ARGUMENT_INVALID")
    entry = get_approved_source(source_id, store_path)
    purposes = entry["approvedPurposes"]
    if len(purposes) != 1 or purposes[0] not in _PURPOSES:
        raise ArtifactBuildError("SOURCE_PURPOSE_AMBIGUOUS")
    purpose = purposes[0]
    mode = entry["artifactMode"]
    if mode not in ARTIFACT_MODES:
        raise ArtifactBuildError("BUILD_MODE_INVALID")
    if mode == "baseline-record" and purpose != BASELINE_PURPOSE:
        raise ArtifactBuildError("BASELINE_MODE_PURPOSE_INVALID")
    record = entry["record"]
    dataset = Path(dataset_path)
    pins = entry["pins"]
    if len(pins) != 1:
        raise ArtifactBuildError("SOURCE_PIN_AMBIGUOUS")
    try:
        verify_pin_bytes(pins[0], dataset)
    except SourceStoreError as exc:
        raise ArtifactBuildError(f"BUILD_{exc.reason}") from None

    adapter = get_adapter(entry["adapter"])
    root = Path(out_root)
    final_dir = root / f"{source_id}-{record['version']}"
    if final_dir.exists():
        raise ArtifactBuildError("BUILD_TARGET_EXISTS")
    root.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".staging-", dir=root))
    try:
        artifact_path = staging / ARTIFACT_FILENAME
        digest = hashlib.sha256()
        size = 0
        record_count = 0
        stats: dict[str, int] = {}
        metadata_rows: list[dict] = []
        batch_receipts: list[dict] = []
        with artifact_path.open("wb") as handle:
            rows = adapter(
                str(dataset),
                stats,
                {"acquiredAt": pins[0]["acquiredAt"]},
                record["version"],
                metadata_rows,
            )
            for batch in _iter_batches(rows, batch_size):
                result, emitted = _clean_batch(mode, record, batch, purpose)
                for payload in emitted:
                    line = _canonical_line(payload)
                    handle.write(line)
                    digest.update(line)
                    size += len(line)
                record_count += len(batch)
                batch_receipts.append(
                    {
                        "acceptedCount": result.quality_report["acceptedCount"],
                        "patternsVersion": result.patterns_version,
                        "cleaningPipelineVersion": result.cleaning_pipeline_version,
                    }
                )
            handle.flush()
            os.fsync(handle.fileno())
        metadata_entry = None
        if metadata_rows:
            # DE-local per-record metadata (outside the Qdrant payload):
            # one line per emitted payload, same deterministic order.
            metadata_digest = hashlib.sha256()
            metadata_size = 0
            metadata_path = staging / METADATA_FILENAME
            with metadata_path.open("wb") as mhandle:
                for row in metadata_rows:
                    line = _canonical_line(row)
                    mhandle.write(line)
                    metadata_digest.update(line)
                    metadata_size += len(line)
                mhandle.flush()
                os.fsync(mhandle.fileno())
            metadata_entry = {
                "file": METADATA_FILENAME,
                "sha256": metadata_digest.hexdigest(),
                "byteLength": metadata_size,
                "recordCount": len(metadata_rows),
            }
        evidence = {
            "evidenceVersion": "de-cleaned-artifact-evidence-v1",
            "trustAnchor": False,
            "note": "Inspection metadata regenerated by trusted builds; not accepted as proof of origin anywhere.",
            "storeVersion": STORE_VERSION,
            "sourceId": source_id,
            "sourceVersion": record["version"],
            "purpose": purpose,
            "artifactMode": mode,
            "sourceDecision": "ACCEPTED",
            "recordCount": record_count,
            "batchCount": len(batch_receipts),
            "batches": batch_receipts,
            "adapterStats": dict(sorted(stats.items())),
            "registrySchemaVersion": REGISTRY_SCHEMA_VERSION,
            "artifact": {
                "file": ARTIFACT_FILENAME,
                "sha256": digest.hexdigest(),
                "byteLength": size,
            },
        }
        if metadata_entry is not None:
            evidence["metadata"] = metadata_entry
        (staging / EVIDENCE_FILENAME).write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        os.replace(staging, final_dir)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return {
        "action": "build-cleaned-artifact",
        "status": "ok",
        "sourceId": source_id,
        "sourceVersion": record["version"],
        "purpose": purpose,
        "artifactMode": mode,
        "recordCount": record_count,
        "adapterStats": dict(sorted(stats.items())),
        "artifactSha256": evidence["artifact"]["sha256"],
        "artifactByteLength": evidence["artifact"]["byteLength"],
        "artifactDir": str(final_dir),
    }


def build_manifest_for_artifact(
    build_summary: dict[str, Any],
    manifest_out: str | Path,
    *,
    dataset_version: str,
    leakage_report_digest: str,
    patterns_version: str,
    known_manifest_paths=(),
) -> dict[str, Any]:
    """Manifest the just-built artifact directory from this run's bytes."""

    from pipelines.manifest_toolkit import build_manifest, write_manifest

    doc = build_manifest(
        purpose=build_summary["purpose"],
        dataset_version=dataset_version,
        evidence={
            "source": f"{STORE_VERSION}:{build_summary['sourceId']}@{build_summary['sourceVersion']}",
            "schema": "contracts/qdrant/payload-schema.json",
            "processing": f"cleaning:{CLEANING_PIPELINE_VERSION}:{patterns_version}",
            "config": "config/embeddings.json",
        },
        data_root=build_summary["artifactDir"],
        leakage_report_digest=leakage_report_digest,
    )
    return write_manifest(
        doc, manifest_out, known_manifest_paths=list(known_manifest_paths)
    )


def guard_manifest_data_root(data_root: str | Path) -> None:
    """Reject manifesting a cleaned-artifact directory whose bytes no
    longer match its recorded artifact digests.

    This is a consistency guard for trusted-build outputs (integrity),
    never an origin proof: origin is established only by re-running
    ``build_cleaned_artifact`` from the committed store and pinned bytes.

    Legacy compatibility: a plain data directory containing none of
    the recognized cleaned-artifact filenames is a no-op. Once any
    recognized file (artifact, metadata, or evidence) is present,
    valid non-symlink evidence is required, every claimed file must
    be the canonical regular non-symlink file inside the root, and
    its bytes must match the recorded SHA-256 and byte length.
    Presence is tested with lexists so broken symlinks count as
    present (and therefore fail closed below, never pass silently).
    """

    root = Path(data_root)
    artifact_path = root / ARTIFACT_FILENAME
    metadata_path = root / METADATA_FILENAME
    evidence_path = root / EVIDENCE_FILENAME
    if not any(
        os.path.lexists(path)
        for path in (artifact_path, metadata_path, evidence_path)
    ):
        return
    if evidence_path.is_symlink() or not evidence_path.is_file():
        raise ArtifactBuildError("ARTIFACT_EVIDENCE_FILE_MISSING")
    try:
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        raise ArtifactBuildError("ARTIFACT_EVIDENCE_UNREADABLE") from None
    if type(evidence) is not dict:
        raise ArtifactBuildError("ARTIFACT_EVIDENCE_UNREADABLE")
    # Top-level recordCount (written by build_cleaned_artifact) must be
    # an exact non-bool integer >= 0; missing/malformed -> shape-invalid.
    top_record_count = evidence.get("recordCount")
    if type(top_record_count) is not int or top_record_count < 0:
        raise ArtifactBuildError("ARTIFACT_EVIDENCE_SHAPE_INVALID")

    def _digest_fields_valid(entry: object, expected_file: str, keys: set) -> bool:
        return (
            type(entry) is dict
            and set(entry) == keys
            and entry["file"] == expected_file
            and type(entry["sha256"]) is str
            and len(entry["sha256"]) == 64
            and all(c in "0123456789abcdef" for c in entry["sha256"])
            and type(entry["byteLength"]) is int
            and entry["byteLength"] >= 0
        )

    artifact = evidence.get("artifact")
    if not _digest_fields_valid(
        artifact, ARTIFACT_FILENAME, {"file", "sha256", "byteLength"}
    ):
        raise ArtifactBuildError("ARTIFACT_EVIDENCE_SHAPE_INVALID")
    metadata = evidence.get("metadata")
    if metadata is not None:
        if not _digest_fields_valid(
            metadata,
            METADATA_FILENAME,
            {"file", "sha256", "byteLength", "recordCount"},
        ) or type(metadata["recordCount"]) is not int or metadata["recordCount"] < 0:
            raise ArtifactBuildError("ARTIFACT_EVIDENCE_SHAPE_INVALID")
    elif os.path.lexists(metadata_path):
        # Metadata bytes present without corresponding evidence.
        raise ArtifactBuildError("ARTIFACT_EVIDENCE_FILE_MISSING")

    def _verify_file(path: Path, entry: dict) -> None:
        if path.is_symlink() or not path.is_file():
            raise ArtifactBuildError("ARTIFACT_EVIDENCE_FILE_MISSING")
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
                size += len(chunk)
        if digest.hexdigest() != entry["sha256"] or size != entry["byteLength"]:
            raise ArtifactBuildError("ARTIFACT_EVIDENCE_MISMATCH")

    _verify_file(artifact_path, artifact)
    if metadata is not None:
        _verify_file(metadata_path, metadata)


__all__ = [
    "ARTIFACT_FILENAME",
    "ArtifactBuildError",
    "EVIDENCE_FILENAME",
    "METADATA_FILENAME",
    "RECORD_CHUNK",
    "build_cleaned_artifact",
    "build_manifest_for_artifact",
    "guard_manifest_data_root",
]
