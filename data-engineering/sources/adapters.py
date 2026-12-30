"""Raw-to-payload adapters for the committed approved sources (Subtask 4).

Each adapter (1) validates the local dataset bytes structurally, in a
deterministic row order, against the identities recorded in the
DE-T-021 evidence review, and (2) maps rows into the exact existing
nine-field payload contract. Row payloads returned here carry NO
``purpose`` field; the build layer attaches purpose from the committed
store and then runs the authoritative ``cleaning.pipeline.clean_records``.

Approved-mapping status (evidence-driven, NOT guessed):

- ``arafacts``: pinned-file structure is validated against the authors'
  documented schema. The payload mapping is BLOCKED: the category
  normalization from the source labels
  (``False``/``Partly-false``/``Sarcasm``/``True``) to the frozen
  payload category enum (``Scam``/``Misinformation``/``Normal``) is not
  recorded in any approved evidence, and the exact column set of the
  pinned parquet file was not verified. Iteration raises
  ``ADAPTER_MAPPING_APPROVAL_REQUIRED:arafacts``.
- ``afnd``: outer/nested zip structure and the uniform record schema
  ``{title, text, published date}`` are validated. The payload mapping
  is BLOCKED: the ``undecided`` source label has no category-enum
  representation, and AFND article URLs are anonymized as ``source_N``
  (no per-record URL exists), while the payload contract requires a
  public URL for every text source type whose URL is not reserved-null.
  Iteration raises ``ADAPTER_MAPPING_APPROVAL_REQUIRED:afnd``.

A source being readable/validatable does NOT mean its payloads are
approved; mapping requires a recorded owner decision (DE). Errors never
echo row content, PII, or file paths.
"""

from __future__ import annotations

import json
import re
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Callable, Iterator

PAYLOAD_FIELDS = (
    "sourceType",
    "title",
    "url",
    "text",
    "category",
    "sourceName",
    "license",
    "datasetVersion",
    "ingestedAt",
)

# Documented AraFacts authors' schema (DE-T-021 review, field list).
ARAFCTS_DOCUMENTED_COLUMNS = frozenset(
    {
        "ClaimID",
        "claim",
        "description",
        "source",
        "date",
        "source_label",
        "normalized_label",
        "source_category",
        "normalized_category",
        "source_url",
        "claim_urls",
        "evidence_urls",
        "claim_type",
    }
)
ARAFCTS_EXPECTED_ROWS = 6222  # pinned release count (DE-T-021 evidence)
AFND_RECORD_KEYS = frozenset({"title", "text", "published date"})
AFND_EXPECTED_TOTAL = 606912
AFND_EXPECTED_SOURCES = 134
_AFND_SOURCE_RE = re.compile(r"^AFND/Dataset/source_(\d+)/scraped_articles\.json$")
_AFND_NESTED_MEMBER_RE = re.compile(r"(^|/)AFND\.zip$")


class AdapterError(ValueError):
    """Adapter validation or mapping failed; reason codes only."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def _load_parquet_rows(dataset_path: Path) -> list[dict]:
    try:
        import pyarrow.parquet as pq  # lazy: optional dependency
    except ImportError:
        raise AdapterError("PARQUET_DEPENDENCY_UNAVAILABLE") from None
    try:
        table = pq.read_table(str(dataset_path))
    except Exception:
        raise AdapterError("SOURCE_SCHEMA_MISMATCH") from None
    return table.to_pylist()


def _validate_arafacts_structure(dataset_path: Path) -> list[dict]:
    rows = _load_parquet_rows(Path(dataset_path))
    if not rows:
        raise AdapterError("SOURCE_SCHEMA_MISMATCH")
    first = rows[0]
    if type(first) is not dict:
        raise AdapterError("SOURCE_SCHEMA_MISMATCH")
    # Containment-only check: the pinned release's documented fields must
    # be present. The exact column set of the pinned parquet file is not
    # recorded in retained evidence, so equality would exceed the
    # evidence; unmapped/extra structure fails at the (blocked) mapping.
    if not ARAFCTS_DOCUMENTED_COLUMNS <= set(first):
        raise AdapterError("SOURCE_SCHEMA_MISMATCH")
    if len(rows) != ARAFCTS_EXPECTED_ROWS:
        raise AdapterError("SOURCE_ROW_COUNT_MISMATCH")
    return rows


def iter_arafacts_payload_rows(dataset_path: str | Path) -> Iterator[dict]:
    rows = _validate_arafacts_structure(Path(dataset_path))
    # Structural validation passed; label->category and field mapping are
    # not covered by approved evidence. Fail closed without guessing.
    del rows
    raise AdapterError("ADAPTER_MAPPING_APPROVAL_REQUIRED:arafacts")


def _open_afnd_nested_zip(dataset_path: Path) -> zipfile.ZipFile:
    try:
        with zipfile.ZipFile(Path(dataset_path)) as outer:
            nested_name = None
            for name in outer.namelist():
                if _AFND_NESTED_MEMBER_RE.search(name):
                    nested_name = name
                    break
            if nested_name is None:
                raise AdapterError("SOURCE_SCHEMA_MISMATCH")
            nested_bytes = outer.read(nested_name)
    except zipfile.BadZipFile:
        raise AdapterError("SOURCE_ARCHIVE_INVALID") from None
    except OSError:
        raise AdapterError("SOURCE_ARCHIVE_INVALID") from None
    try:
        return zipfile.ZipFile(BytesIO(nested_bytes))
    except zipfile.BadZipFile:
        raise AdapterError("SOURCE_ARCHIVE_INVALID") from None


def _validate_afnd_records(records: object, source_name: str) -> list[dict]:
    if type(records) is not list:
        raise AdapterError("SOURCE_SCHEMA_MISMATCH")
    for record in records:
        if type(record) is not dict or frozenset(record) != AFND_RECORD_KEYS:
            raise AdapterError("SOURCE_SCHEMA_MISMATCH")
        if any(type(record[key]) is not str for key in AFND_RECORD_KEYS):
            raise AdapterError("SOURCE_SCHEMA_MISMATCH")
    del source_name
    return records


def _validate_afnd_structure(dataset_path: Path) -> list[tuple[int, list[dict]]]:
    nested = _open_afnd_nested_zip(dataset_path)
    try:
        names = set(nested.namelist())
        if "AFND/sources.json" not in names:
            raise AdapterError("SOURCE_SCHEMA_MISMATCH")
        try:
            sources_doc = json.loads(nested.read("AFND/sources.json").decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise AdapterError("SOURCE_SCHEMA_MISMATCH") from None
        if (
            type(sources_doc) is not dict
            or len(sources_doc) != AFND_EXPECTED_SOURCES
        ):
            raise AdapterError("SOURCE_SCHEMA_MISMATCH")
        per_source: list[tuple[int, list[dict]]] = []
        for name in sorted(names, key=lambda item: int(_AFND_SOURCE_RE.match(item).group(1))
                           if _AFND_SOURCE_RE.match(item) else -1):
            match = _AFND_SOURCE_RE.match(name)
            if not match:
                continue
            try:
                doc = json.loads(nested.read(name).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                raise AdapterError("SOURCE_SCHEMA_MISMATCH") from None
            if type(doc) is not dict or set(doc) != {"articles"}:
                raise AdapterError("SOURCE_SCHEMA_MISMATCH")
            per_source.append((int(match.group(1)), _validate_afnd_records(doc["articles"], name)))
        if len(per_source) != AFND_EXPECTED_SOURCES:
            raise AdapterError("SOURCE_SCHEMA_MISMATCH")
        total = sum(len(records) for _, records in per_source)
        if total != AFND_EXPECTED_TOTAL:
            raise AdapterError("SOURCE_ROW_COUNT_MISMATCH")
        return per_source
    finally:
        nested.close()


def iter_afnd_payload_rows(dataset_path: str | Path) -> Iterator[dict]:
    _validate_afnd_structure(Path(dataset_path))
    # Uniform {title, text, published date} structure validated; the
    # undecided label has no category-enum representation and no
    # per-record public URL exists (anonymized sources). Fail closed.
    raise AdapterError("ADAPTER_MAPPING_APPROVAL_REQUIRED:afnd")


# Test seam: the trusted build resolves adapters from this table. Real
# entries only; same-process test injection is covered by the documented
# trust boundary (no protection against deliberate same-process code).
ADAPTERS: dict[str, Callable[[str | Path], Iterator[dict]]] = {
    "arafacts": iter_arafacts_payload_rows,
    "afnd": iter_afnd_payload_rows,
}


def get_adapter(name: object) -> Callable[[str | Path], Iterator[dict]]:
    adapter = ADAPTERS.get(name) if type(name) is str else None
    if adapter is None:
        raise AdapterError("ADAPTER_NOT_REGISTERED")
    return adapter


__all__ = [
    "ADAPTERS",
    "ARAFCTS_DOCUMENTED_COLUMNS",
    "ARAFCTS_EXPECTED_ROWS",
    "AFND_RECORD_KEYS",
    "AFND_EXPECTED_TOTAL",
    "AFND_EXPECTED_SOURCES",
    "PAYLOAD_FIELDS",
    "AdapterError",
    "get_adapter",
    "iter_afnd_payload_rows",
    "iter_arafacts_payload_rows",
]
