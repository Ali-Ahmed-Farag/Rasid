"""Committed DE source store for the Alternative C trusted build path.

The store is a Git-tracked, DE-local projection of the owner-approved
source selection recorded in ``docs/task.md`` (DE-T-021 closure,
2026-12-25): each entry pairs a registry record (validated by the
existing DE-T-020 contract ``sources.registry.validate_record``) with
the approved purposes and the full pinned file identity (name +
complete SHA-256 + byte length where recorded). It is a provisional
local serialization, not a shared registry schema; no new registry
fields are introduced (``approvedPurposes``/``pins``/``adapter`` are
store-envelope metadata, not part of the registry record itself).

Trust model: the trusted build path resolves source metadata ONLY
through this module (``get_approved_source``), from the committed
default store. Callers may select a source id and point at local
dataset bytes; they cannot replace the record, purposes, pins, or
adapter. The store is intentionally independent of ``cleaning`` and
``qdrant`` modules so both build and manifest layers can consume it
without import cycles.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from .registry import validate_record

STORE_VERSION = "de-sources-store-v2"
_SOURCE_ID_RE = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
# Mirrors pipelines.manifests._PURPOSES without importing pipelines
# (store must stay a leaf); the build entry point cross-checks.
_STORE_PURPOSES = frozenset(
    {"kb", "baseline", "prompt_examples", "test_open", "test_egy"}
)
ARTIFACT_MODES = frozenset({"qdrant-payload", "baseline-record"})
_ENTRY_KEYS = frozenset(
    {"sourceId", "approvedPurposes", "adapter", "pins", "record", "artifactMode"}
)
_PIN_KEYS = frozenset({"file", "sha256", "byteLength", "acquiredAt"})


class SourceStoreError(ValueError):
    """The committed source store is missing, malformed, or inconsistent."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def default_store_path() -> Path:
    return (
        Path(__file__).resolve().parent.parent
        / "contracts"
        / "sources"
        / "approved-sources.json"
    )


def _load_store(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_bytes()
    except OSError:
        raise SourceStoreError("SOURCE_STORE_UNREADABLE") from None
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise SourceStoreError("SOURCE_STORE_INVALID_JSON") from None
    if type(doc) is not dict or doc.get("storeVersion") != STORE_VERSION:
        raise SourceStoreError("SOURCE_STORE_VERSION_UNSUPPORTED")
    entries = doc.get("sources")
    if type(entries) is not list or not entries:
        raise SourceStoreError("SOURCE_STORE_ENTRIES_INVALID")
    return doc


def load_approved_sources(path: str | Path | None = None) -> dict[str, dict]:
    """Validate the whole committed store; return {sourceId: entry}.

    Fail-closed on: malformed entries, duplicate source ids, invalid
    registry records, unknown/duplicate purposes, empty pins, or bad
    digest shapes. Errors never echo record contents.
    """

    store = _load_store(Path(path) if path is not None else default_store_path())
    result: dict[str, dict] = {}
    for entry in store["sources"]:
        if type(entry) is not dict or set(entry) != _ENTRY_KEYS:
            raise SourceStoreError("SOURCE_STORE_ENTRY_SHAPE_INVALID")
        source_id = entry["sourceId"]
        if type(source_id) is not str or _SOURCE_ID_RE.fullmatch(source_id) is None:
            raise SourceStoreError("SOURCE_STORE_ENTRY_ID_INVALID")
        if source_id in result:
            raise SourceStoreError("SOURCE_STORE_DUPLICATE_ID")
        purposes = entry["approvedPurposes"]
        if (
            type(purposes) is not list
            or not purposes
            or any(p not in _STORE_PURPOSES for p in purposes)
            or len(set(purposes)) != len(purposes)
        ):
            raise SourceStoreError("SOURCE_STORE_PURPOSES_INVALID")
        adapter = entry["adapter"]
        if type(adapter) is not str or not _SOURCE_ID_RE.fullmatch(adapter):
            raise SourceStoreError("SOURCE_STORE_ADAPTER_INVALID")
        mode = entry["artifactMode"]
        if mode not in ARTIFACT_MODES:
            raise SourceStoreError("SOURCE_STORE_MODE_INVALID")
        pins = entry["pins"]
        if type(pins) is not list or not pins:
            raise SourceStoreError("SOURCE_STORE_PINS_INVALID")
        for pin in pins:
            if type(pin) is not dict or set(pin) != _PIN_KEYS:
                raise SourceStoreError("SOURCE_STORE_PINS_INVALID")
            if (
                type(pin["file"]) is not str
                or not pin["file"]
                or type(pin["sha256"]) is not str
                or _SHA256_RE.fullmatch(pin["sha256"]) is None
                or not (pin["byteLength"] is None or (type(pin["byteLength"]) is int and pin["byteLength"] >= 0))
            ):
                raise SourceStoreError("SOURCE_STORE_PINS_INVALID")
            acquired = pin["acquiredAt"]
            if acquired is not None:
                # Immutable acquisition date: strict shape AND calendar
                # validity (same rule style as the registry contract).
                if type(acquired) is not str or _DATE_RE.fullmatch(acquired) is None:
                    raise SourceStoreError("SOURCE_STORE_PINS_INVALID")
                try:
                    date.fromisoformat(acquired)
                except ValueError:
                    raise SourceStoreError("SOURCE_STORE_PINS_INVALID") from None
        record = entry["record"]
        if validate_record(record):
            raise SourceStoreError("SOURCE_STORE_RECORD_INVALID")
        assert isinstance(record, dict)
        if record["sourceId"] != source_id:
            raise SourceStoreError("SOURCE_STORE_RECORD_ID_MISMATCH")
        result[source_id] = entry
    return result


def get_approved_source(source_id: object, path: str | Path | None = None) -> dict:
    """Return a deep-detached entry for one committed, approved source.

    The trusted build path must use this (default store) to resolve
    record/purposes/pins/adapter; nothing here accepts caller metadata
    as a substitute.
    """

    if type(source_id) is not str or not _SOURCE_ID_RE.fullmatch(source_id):
        raise SourceStoreError("SOURCE_ID_INVALID")
    sources = load_approved_sources(path)
    entry = sources.get(source_id)
    if entry is None:
        raise SourceStoreError("SOURCE_NOT_APPROVED")
    return json.loads(json.dumps(entry))


def verify_pin_bytes(pin: dict, file_path: str | Path) -> None:
    """Stream-hash a local file and require an exact pin match.

    Fail-closed reasons only; file contents are never echoed. The
    filename must match the pinned file identity (basename) before any
    hashing work is done.
    """

    path = Path(file_path)
    if path.name != Path(pin["file"]).name:
        raise SourceStoreError("SOURCE_PIN_FILE_MISMATCH")
    digest = hashlib.sha256()
    size = 0
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
                size += len(chunk)
    except OSError:
        raise SourceStoreError("SOURCE_BYTES_UNREADABLE") from None
    if pin["byteLength"] is not None and size != pin["byteLength"]:
        raise SourceStoreError("SOURCE_PIN_LENGTH_MISMATCH")
    if digest.hexdigest() != pin["sha256"]:
        raise SourceStoreError("SOURCE_PIN_HASH_MISMATCH")


__all__ = [
    "ARTIFACT_MODES",
    "STORE_VERSION",
    "SourceStoreError",
    "default_store_path",
    "get_approved_source",
    "load_approved_sources",
    "verify_pin_bytes",
]
