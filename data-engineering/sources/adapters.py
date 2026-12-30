"""Raw-to-record adapters for the committed approved sources (1C.4).

Adapters are called by ``cleaning.artifacts.build_cleaned_artifact``
with the signature ``adapter(dataset_path, stats, acquisition)``:

- ``stats``: a mutable dict for content-free aggregate counts (integers
  only) contributed by the adapter and reported in the build evidence.
- ``acquisition``: the immutable acquisition metadata stored with the
  committed pin (``{"acquiredAt": "YYYY-MM-DD" | None}``). Ingest-time
  values may ONLY be derived from it — never from wall-clock, never
  from publication/claim dates.

AraFacts (qdrant-payload mode, purpose ``kb``) — approved DE decisions
implemented here: ``sourceType=FactCheck`` (verified enum member),
``title`` from ``claim`` (over-limit title aborts the ENTIRE build —
never truncated), ``url`` from ``source_url``, ``sourceName`` from
``source``, ``license`` = ``CC BY-NC 4.0``, ``datasetVersion`` derived
from the committed revision pin, ``ingestedAt`` derived only from the
stored acquisition date, image/video claim types 1/2 deterministically
excluded from the text-only output with aggregate counts (no retention,
no quarantine, no silent drop), and unknown claim types rejected.
STILL BLOCKED pending DS approval: ``category`` mapping (payload enum
``Scam/Misinformation/Normal`` vs the 8 documented-but-unenumerated
``normalized_category`` values and 4 factual ``normalized_label``
values) and ``text`` semantics of ``description``. The adapter fails
closed with ``ADAPTER_MAPPING_APPROVAL_REQUIRED:arafacts`` before any
eligible artifact — after running all approved validations so their
errors surface first.

AFND (baseline-record mode, purpose ``baseline``) yields the dedicated
baseline contract (``cleaning.baseline``), NOT the Qdrant payload
contract: title/text/publishedAt verbatim, anonymized ``source_N``
identity preserved with NO fabricated URL, the exact source-level label
(``credible``/``not credible``/``undecided``) never mapped to payload
categories, and explicit ``labelScope`` inheritance provenance. No
class is dropped or balanced by the adapter; invalid records fail
closed. AFND never touches ``prepare_point``/Qdrant ingestion.

Errors never echo row content or file paths.
"""

from __future__ import annotations

import json
import re
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Callable, Iterator

from cleaning.baseline import BASELINE_LABEL_SCOPE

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
ARAFCTS_SOURCE_TYPE = "FactCheck"  # verified existing enum member
ARAFCTS_LICENSE = "CC BY-NC 4.0"
ARAFCTS_TITLE_MAX = 300  # existing payload contract title limit
# Approved modality policy (deterministic, documented): claim_type 1/2 =
# image/video (DE-T-021 review) excluded from the text-only output;
# claim_type 0 = text included; anything else is UNKNOWN -> fail closed.
ARAFCTS_TEXT_CLAIM_TYPE = 0
ARAFCTS_MODALITY_CLAIM_TYPES = frozenset({1, 2})

# DS-blocked mapping slots: must remain None until DS approves the
# semantic mapping; the adapter checks them after all approved
# validations and fails closed. Do not populate without DS approval.
ARAFCTS_CATEGORY_MAPPING: dict[str, str] | None = None
ARAFCTS_TEXT_SOURCE_FIELD: str | None = None

AFND_RECORD_KEYS = frozenset({"title", "text", "published date"})
AFND_EXPECTED_TOTAL = 606912
AFND_EXPECTED_SOURCES = 134
AFND_SOURCE_LABELS = frozenset({"credible", "not credible", "undecided"})
_AFND_SOURCE_RE = re.compile(r"^AFND/Dataset/source_(\d+)/scraped_articles\.json$")
_AFND_NESTED_MEMBER_RE = re.compile(r"(^|/)AFND\.zip$")


class AdapterError(ValueError):
    """Adapter validation or mapping failed; reason codes only."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def _bump(stats, key: str) -> None:
    if stats is not None:
        stats[key] = stats.get(key, 0) + 1


# --- AraFacts -----------------------------------------------------------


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


def arafacts_claim_type_class(claim_type: object) -> str:
    """text | excluded_modality | raise on unknown values."""

    if type(claim_type) is not int or type(claim_type) is bool:
        raise AdapterError("ARAFCTS_CLAIM_TYPE_UNKNOWN")
    if claim_type == ARAFCTS_TEXT_CLAIM_TYPE:
        return "text"
    if claim_type in ARAFCTS_MODALITY_CLAIM_TYPES:
        return "excluded_modality"
    raise AdapterError("ARAFCTS_CLAIM_TYPE_UNKNOWN")


def arafacts_payload_fields(row: dict, dataset_version: str, acquisition: dict | None) -> dict:
    """Approved AraFacts field derivations (excludes the blocked slots).

    ``datasetVersion`` comes from the committed source revision pin;
    ``ingestedAt`` comes ONLY from the stored immutable acquisition date
    — never the row's ``date`` column, never build time.
    """

    claim = row["claim"]
    if type(claim) is not str or not claim:
        raise AdapterError("ARAFCTS_TITLE_INVALID")
    if len(claim) > ARAFCTS_TITLE_MAX:
        # Approved rule: abort the whole build; never truncate.
        raise AdapterError("ARAFCTS_TITLE_LIMIT_EXCEEDED")
    acquired_at = (acquisition or {}).get("acquiredAt")
    if type(acquired_at) is not str or not acquired_at:
        raise AdapterError("SOURCE_ACQUISITION_METADATA_MISSING")
    return {
        "sourceType": ARAFCTS_SOURCE_TYPE,
        "title": claim,
        "url": row["source_url"],
        "sourceName": row["source"],
        "license": ARAFCTS_LICENSE,
        "datasetVersion": dataset_version,
        "ingestedAt": f"{acquired_at}T00:00:00Z",
    }


def iter_arafacts_payload_rows(
    dataset_path: str | Path,
    stats: dict | None = None,
    acquisition: dict | None = None,
    dataset_version: str | None = None,
) -> Iterator[dict]:
    rows = _validate_arafacts_structure(Path(dataset_path))
    if type(dataset_version) is not str or not dataset_version:
        raise AdapterError("SOURCE_PIN_VERSION_MISSING")
    if ARAFCTS_CATEGORY_MAPPING is None or ARAFCTS_TEXT_SOURCE_FIELD is None:
        # Approved mappings validated first per row is impossible without
        # emitting partial state; validate modality/acquisition/title on
        # the first text row, then fail closed on the DS-blocked slots.
        for row in rows:
            if arafacts_claim_type_class(row["claim_type"]) == "text":
                arafacts_payload_fields(row, dataset_version, acquisition)
                break
        raise AdapterError("ADAPTER_MAPPING_APPROVAL_REQUIRED:arafacts")
    for row in rows:
        kind = arafacts_claim_type_class(row["claim_type"])
        if kind == "excluded_modality":
            _bump(stats, "arafacts_excluded_modality")
            continue
        fields = arafacts_payload_fields(row, dataset_version, acquisition)
        category = ARAFCTS_CATEGORY_MAPPING.get(str(row["normalized_category"]))
        if category is None:
            raise AdapterError("ARAFCTS_CATEGORY_UNMAPPED")
        text = row[ARAFCTS_TEXT_SOURCE_FIELD]
        if type(text) is not str or not text:
            raise AdapterError("ARAFCTS_TEXT_INVALID")
        _bump(stats, "arafacts_included_text")
        yield {**fields, "category": category, "text": text}


# --- AFND (baseline contract) -------------------------------------------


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


def _validate_afnd_records(records: object) -> list[dict]:
    if type(records) is not list:
        raise AdapterError("SOURCE_SCHEMA_MISMATCH")
    for record in records:
        if type(record) is not dict or frozenset(record) != AFND_RECORD_KEYS:
            raise AdapterError("SOURCE_SCHEMA_MISMATCH")
        if any(type(record[key]) is not str for key in AFND_RECORD_KEYS):
            raise AdapterError("SOURCE_SCHEMA_MISMATCH")
    return records


def _validate_afnd_structure(dataset_path: Path) -> tuple[dict[str, str], list[tuple[int, list[dict]]]]:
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
            or any(
                type(label) is not str or label not in AFND_SOURCE_LABELS
                for label in sources_doc.values()
            )
        ):
            raise AdapterError("SOURCE_SCHEMA_MISMATCH")
        per_source: list[tuple[int, list[dict]]] = []
        for name in sorted(
            names,
            key=lambda item: int(_AFND_SOURCE_RE.match(item).group(1))
            if _AFND_SOURCE_RE.match(item)
            else -1,
        ):
            match = _AFND_SOURCE_RE.match(name)
            if not match:
                continue
            try:
                doc = json.loads(nested.read(name).decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                raise AdapterError("SOURCE_SCHEMA_MISMATCH") from None
            if type(doc) is not dict or set(doc) != {"articles"}:
                raise AdapterError("SOURCE_SCHEMA_MISMATCH")
            per_source.append(
                (int(match.group(1)), _validate_afnd_records(doc["articles"]))
            )
        if len(per_source) != AFND_EXPECTED_SOURCES:
            raise AdapterError("SOURCE_SCHEMA_MISMATCH")
        total = sum(len(records) for _, records in per_source)
        if total != AFND_EXPECTED_TOTAL:
            raise AdapterError("SOURCE_ROW_COUNT_MISMATCH")
        return sources_doc, per_source
    finally:
        nested.close()


def _afnd_published_at_is_parseable(value: str) -> bool:
    try:
        datetime.fromisoformat(value)
        return True
    except ValueError:
        return False


def iter_afnd_baseline_records(
    dataset_path: str | Path,
    stats: dict | None = None,
    acquisition: dict | None = None,
    dataset_version: str | None = None,
) -> Iterator[dict]:
    """Yield baseline-contract records preserving source semantics.

    Order is deterministic: sources by numeric ``source_N`` ascending,
    records in file order. Labels are inherited verbatim from
    ``sources.json`` (source-level weak supervision); the scope field
    makes the inheritance explicit. No URL is fabricated; publishedAt
    is the source value, never renamed to ingestedAt.
    """

    sources_doc, per_source = _validate_afnd_structure(Path(dataset_path))
    for source_num, records in per_source:
        source_id = f"source_{source_num}"
        label = sources_doc.get(source_id)
        if label not in AFND_SOURCE_LABELS:
            # Every record must carry its documented source-level label.
            raise AdapterError("AFND_LABEL_PROVENANCE_MISSING")
        for record in records:
            title = record["title"]
            text = record["text"]
            published_at = record["published date"]
            if not title.strip() or not text.strip():
                raise AdapterError("AFND_RECORD_INVALID")
            if not _afnd_published_at_is_parseable(published_at):
                raise AdapterError("AFND_PUBLISHEDAT_INVALID")
            _bump(stats, "afnd_included")
            _bump(stats, f"afnd_label_{label.replace(' ', '_')}")
            yield {
                "title": title,
                "text": text,
                "publishedAt": published_at,
                "sourceId": source_id,
                "label": label,
                "labelScope": BASELINE_LABEL_SCOPE,
            }


# Test seam: the trusted build resolves adapters from this table. Real
# entries only; same-process test injection is covered by the documented
# trust boundary (no protection against deliberate same-process code).
ADAPTERS: dict[str, Callable[..., Iterator[dict]]] = {
    "arafacts": iter_arafacts_payload_rows,
    "afnd": iter_afnd_baseline_records,
}


def get_adapter(name: object) -> Callable[..., Iterator[dict]]:
    adapter = ADAPTERS.get(name) if type(name) is str else None
    if adapter is None:
        raise AdapterError("ADAPTER_NOT_REGISTERED")
    return adapter


__all__ = [
    "ADAPTERS",
    "AFND_EXPECTED_SOURCES",
    "AFND_EXPECTED_TOTAL",
    "AFND_RECORD_KEYS",
    "AFND_SOURCE_LABELS",
    "ARAFCTS_CATEGORY_MAPPING",
    "ARAFCTS_DOCUMENTED_COLUMNS",
    "ARAFCTS_EXPECTED_ROWS",
    "ARAFCTS_LICENSE",
    "ARAFCTS_MODALITY_CLAIM_TYPES",
    "ARAFCTS_SOURCE_TYPE",
    "ARAFCTS_TEXT_CLAIM_TYPE",
    "ARAFCTS_TEXT_SOURCE_FIELD",
    "ARAFCTS_TITLE_MAX",
    "AdapterError",
    "PAYLOAD_FIELDS",
    "arafacts_claim_type_class",
    "arafacts_payload_fields",
    "get_adapter",
    "iter_afnd_baseline_records",
    "iter_arafacts_payload_rows",
]
