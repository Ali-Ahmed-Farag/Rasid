"""Content-free preflight report for a pinned AraFacts parquet source.

SYNTHETIC-TEST STATUS: the pinned AraFacts parquet bytes are NOT
currently available locally, so this capability has only been exercised
against injected synthetic fixtures. NO actual-value verification of
the real pinned file has been performed or claimed.

The report is intentionally aggregate/identity-only and never contains
claims, descriptions, URLs, raw rows, or any other record text:

- ``schema``: exact column names and declared types.
- ``labelValues`` / ``categoryValues`` / ``modalityValues``: distinct
  values with counts for ``normalized_label``, ``normalized_category``,
  and ``claim_type`` ONLY (these are short enum/identifier columns; any
  unexpectedly long value string is reported truncated-hash-free as
  ``"<value-too-long>"`` to stay content-safe).
- ``rowCount``, ``fileSha256``, ``pinMatch``, ``revisionMatch``.

Callers compare ``labelValues`` keys against
``sources.adapters.ARAFCTS_LABEL_CATEGORY_MAP``/Sarcasm and the modality
classes against the approved policy; unexpected values must fail closed
downstream in the adapter/build. This module performs no writes and no
network access.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

_VALUE_SAFE_MAX_LEN = 64


class PreflightError(ValueError):
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def _safe_value(value: object) -> object:
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, str):
        if len(value) > _VALUE_SAFE_MAX_LEN:
            return "<value-too-long>"
        return value
    return f"<{type(value).__name__}>"


def _value_counts(column: object) -> dict:
    counts: dict[str, int] = {}
    for value in column.to_pylist():
        key = repr(_safe_value(value))
        counts[key] = counts.get(key, 0) + 1
    return dict(sorted(counts.items()))


def arafacts_source_preflight(
    dataset_path: str | Path,
    *,
    expected_sha256: str | None = None,
    expected_revision: str | None = None,
    declared_revision: str | None = None,
) -> dict:
    """Generate the aggregate preflight report; fail closed on errors."""

    try:
        import pyarrow.parquet as pq  # lazy: optional dependency
    except ImportError:
        raise PreflightError("PARQUET_DEPENDENCY_UNAVAILABLE") from None
    path = Path(dataset_path)
    try:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        raise PreflightError("SOURCE_BYTES_UNREADABLE") from None
    file_sha = digest.hexdigest()

    try:
        table = pq.read_table(str(path))
    except Exception:
        raise PreflightError("SOURCE_SCHEMA_MISMATCH") from None

    columns = {}
    for field in table.schema:
        columns[str(field.name)] = str(field.type)
    required = {"normalized_label", "normalized_category", "claim_type"}
    missing = required - set(columns)
    if missing:
        raise PreflightError("SOURCE_SCHEMA_MISMATCH")

    report = {
        "action": "arafacts-source-preflight",
        "status": "ok",
        "rowCount": table.num_rows,
        "schema": dict(sorted(columns.items())),
        "labelValues": _value_counts(table.column("normalized_label")),
        "categoryValues": _value_counts(table.column("normalized_category")),
        "modalityValues": _value_counts(table.column("claim_type")),
        "fileSha256": file_sha,
        "pinMatch": None if expected_sha256 is None else file_sha == expected_sha256,
        "revisionMatch": (
            None
            if expected_revision is None
            else bool(declared_revision) and declared_revision == expected_revision
        ),
        "valueVerificationStatus": "UNVERIFIED_UNTIL_ACQUISITION",
        "note": "aggregate/identity report only; no record text included",
    }
    return report


__all__ = ["PreflightError", "arafacts_source_preflight"]
