"""Raw-to-record adapters for the committed approved sources (1C.4).

Adapters are called by ``cleaning.artifacts.build_cleaned_artifact``
with the signature ``adapter(dataset_path, stats, acquisition,
dataset_version, metadata)``:

- ``stats``: a mutable dict for content-free aggregate counts (integers
  only) contributed by the adapter and reported in the build evidence.
- ``acquisition``: the immutable acquisition metadata stored with the
  committed pin (``{"acquiredAt": "YYYY-MM-DD" | None}``). Ingest-time
  values may ONLY be derived from it — never from wall-clock, never
  from publication/claim dates.

AraFacts (qdrant-payload mode, purpose ``kb``) — DS-approved semantic
mappings (Phase 1C.5) implemented here: ``sourceType=FactCheck``;
``title`` from ``claim`` (over-limit aborts the ENTIRE build — never
truncated); ``text`` from ``description`` (Claim Description semantics
only: not article content, not verification evidence, never joined with
``AraFacts_content.csv``); ``url`` from ``source_url``; ``sourceName``
from ``source``; ``license`` = ``CC BY-NC 4.0``; ``datasetVersion`` from
the committed revision pin; ``ingestedAt`` ONLY from the stored
immutable acquisition date. Payload ``category`` maps the FACTUAL
``normalized_label``: False/Partly-False -> ``Misinformation``,
True -> ``Normal`` (the approved schema has no independent fraud
indicator; the guard fails closed if one is ever introduced), Sarcasm ->
deterministic exclusion with aggregate counts; unknown/missing labels
or claim types reject the whole build. Topical ``normalized_category``
values are preserved UNMAPPED in DE-local per-record metadata keyed by
the verified-unique ``ClaimID`` — never added to the Qdrant payload.

AFND (baseline-record mode, purpose ``baseline``) yields the dedicated
baseline contract (``cleaning.baseline``), NOT the Qdrant payload
contract: title/text/publishedAt verbatim, anonymized ``source_N``
identity preserved with NO fabricated URL, the exact source-level label
(``credible``/``not credible``/``undecided``) never mapped to payload
categories, and ``labelScope = "source"`` recording that each article
inherits a source-level weak label. No class is dropped or balanced by
the adapter; invalid records fail closed. AFND never touches
``prepare_point``/Qdrant ingestion.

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

# DS-approved factual-label mapping (Phase 1C.5). Source review records
# the Partly-False verdict as "Partly-false"; both approved spellings
# carry the same semantics and map to Misinformation. Topical values
# (normalized_category / source_category) are NEVER mapped here.
# Scam is never derived from topic, text, source name, or falsity.
ARAFCTS_LABEL_CATEGORY_MAP = {
    "False": "Misinformation",
    "Partly-False": "Misinformation",
    "Partly-false": "Misinformation",
    "True": "Normal",
}
ARAFCTS_SARCASM_LABEL = "Sarcasm"  # deterministic exclusion, counted
# The approved AraFacts schema (DE-T-021 review field list) contains NO
# independent fraud indicator: every documented column is identity,
# claim/description text, site name, date, factual label, topical
# category, URL(s), or modality. ``True -> Normal`` therefore applies
# under the DS-approved no-independent-fraud-indicator condition. If a
# future verified schema introduces fraud-indicator columns, name them
# here; any PRESENT indicator value then fails the build closed rather
# than being forced to Normal or invented into Scam.
ARAFCTS_INDEPENDENT_FRAUD_INDICATORS: frozenset[str] = frozenset()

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


def arafacts_category_for_label(normalized_label: object) -> str | None:
    """Map the FACTUAL label to a payload category; None = Sarcasm.

    Unknown, missing, or non-string labels raise: they reject the whole
    build (no silent drop, no quarantine). Returns None only for the
    approved deterministic Sarcasm exclusion.
    """

    if type(normalized_label) is not str:
        raise AdapterError("ARAFCTS_LABEL_INVALID")
    if normalized_label == ARAFCTS_SARCASM_LABEL:
        return None
    try:
        category = ARAFCTS_LABEL_CATEGORY_MAP[normalized_label]
    except KeyError:
        raise AdapterError("ARAFCTS_LABEL_UNKNOWN") from None
    return category


def _arafacts_text_from_description(row: dict) -> str:
    # DS-approved: ``description`` is the Claim Description — NOT full
    # article content, NOT independent verification evidence, and never
    # joined with AraFacts_content.csv (no content fetch exists here).
    text = row.get("description")
    if type(text) is not str or not text.strip():
        raise AdapterError("ARAFCTS_TEXT_INVALID")
    return text


def iter_arafacts_payload_rows(
    dataset_path: str | Path,
    stats: dict | None = None,
    acquisition: dict | None = None,
    dataset_version: str | None = None,
    metadata: list | None = None,
) -> Iterator[dict]:
    """Yield Qdrant-shaped payload rows; append DE-local claim metadata.

    ``metadata`` (when provided by the trusted build) receives one
    content-safe dict per emitted payload, in the same deterministic
    order: the stable ``ClaimID`` (verified unique non-empty string —
    the association stops the build if unsafe), the ORIGINAL topical
    ``normalized_category`` (never mapped), and the ORIGINAL factual
    ``normalized_label``/``source_label`` preserved as recorded.
    """

    rows = _validate_arafacts_structure(Path(dataset_path))
    if type(dataset_version) is not str or not dataset_version:
        raise AdapterError("SOURCE_PIN_VERSION_MISSING")
    seen_ids: set[str] = set()
    for row in rows:
        kind = arafacts_claim_type_class(row.get("claim_type"))
        if kind == "excluded_modality":
            _bump(stats, "arafacts_excluded_modality")
            continue
        # Fraud-indicator guard: none exist in the approved schema; a
        # future-listed indicator present on a row fails the build.
        for indicator in ARAFCTS_INDEPENDENT_FRAUD_INDICATORS:
            if row.get(indicator) is not None:
                raise AdapterError("ARAFCTS_FRAUD_INDICATOR_PRESENT")
        fields = arafacts_payload_fields(row, dataset_version, acquisition)
        category = arafacts_category_for_label(row.get("normalized_label"))
        if category is None:  # approved deterministic Sarcasm exclusion
            _bump(stats, "arafacts_excluded_sarcasm")
            continue
        text = _arafacts_text_from_description(row)
        claim_id = row.get("ClaimID")
        if type(claim_id) is not str or not claim_id.strip() or claim_id in seen_ids:
            # No safe stable association -> stop instead of ambiguous metadata.
            raise AdapterError("ARAFCTS_METADATA_ID_INVALID")
        seen_ids.add(claim_id)
        if metadata is not None:
            topical = row.get("normalized_category")
            source_label = row.get("source_label")
            metadata.append(
                {
                    "claimId": claim_id,
                    "normalizedLabel": row["normalized_label"],
                    "normalizedCategory": topical if type(topical) is str else None,
                    "sourceLabel": source_label if type(source_label) is str else None,
                }
            )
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
    metadata: list | None = None,
) -> Iterator[dict]:
    """Yield baseline-contract records preserving source semantics.

    The baseline contract already carries its full provenance per
    record; ``metadata`` is accepted for build-signature compatibility
    and intentionally unused (no separate Qdrant-shaped payload exists).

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
    "ARAFCTS_DOCUMENTED_COLUMNS",
    "ARAFCTS_EXPECTED_ROWS",
    "ARAFCTS_INDEPENDENT_FRAUD_INDICATORS",
    "ARAFCTS_LABEL_CATEGORY_MAP",
    "ARAFCTS_LICENSE",
    "ARAFCTS_MODALITY_CLAIM_TYPES",
    "ARAFCTS_SARCASM_LABEL",
    "ARAFCTS_SOURCE_TYPE",
    "ARAFCTS_TEXT_CLAIM_TYPE",
    "ARAFCTS_TITLE_MAX",
    "AdapterError",
    "PAYLOAD_FIELDS",
    "arafacts_claim_type_class",
    "arafacts_category_for_label",
    "arafacts_payload_fields",
    "get_adapter",
    "iter_afnd_baseline_records",
    "iter_arafacts_payload_rows",
]
