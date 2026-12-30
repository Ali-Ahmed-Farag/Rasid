"""UUIDv5 point identity generation from the frozen identity contract.

The contract file ``contracts/qdrant/identity-contract.json`` is the single
source of truth for both namespace UUIDs. This module loads and
shape-validates it fail-closed, caches the parsed namespaces for the default
contract, and generates deterministic point IDs:

- Reports: ``UUIDv5(RasidReportNamespace, reportId)`` where ``reportId``
  must already be a canonical lowercase hyphenated UUID.
- Knowledge Base: ``UUIDv5(RasidKbNamespace, sourceId + ":" + recordId)``
  with UTF-8 name bytes, no trimming, and no case normalization.

No UUID namespaces are invented here, and no point ID is ever added to the
payload fields. Empty ``sourceId``/``recordId`` handling remains unspecified
at the contract level; this layer therefore imposes no empty-string
rejection beyond the approved type and colon rules.
"""

from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REASON_CONTRACT_UNREADABLE = "CONTRACT_UNREADABLE"
REASON_CONTRACT_INVALID = "CONTRACT_INVALID"
REASON_INVALID_REPORT_ID = "INVALID_REPORT_ID"
REASON_INVALID_SOURCE_ID = "INVALID_SOURCE_ID"
REASON_INVALID_RECORD_ID = "INVALID_RECORD_ID"

_REPORT_ID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
)

_EXPECTED_NAMESPACE_KINDS = {
    "RasidReportNamespace": "report",
    "RasidKbNamespace": "knowledge_base",
}


class IdentityContractError(ValueError):
    """The frozen identity contract could not be loaded or is invalid."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class IdentityInputError(ValueError):
    """An identity input violates the frozen identity rules."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@dataclass(frozen=True)
class IdentityNamespaces:
    """Parsed frozen namespaces cached from the identity contract."""

    report: uuid.UUID
    knowledge_base: uuid.UUID


_CACHED_NAMESPACES: IdentityNamespaces | None = None


def default_identity_contract_path() -> Path:
    """Return the fixed identity contract path relative to this module."""

    return (
        Path(__file__).resolve().parent.parent
        / "contracts"
        / "qdrant"
        / "identity-contract.json"
    )


def _validate_contract_shape(contract: object) -> dict[str, Any]:
    if type(contract) is not dict:
        raise IdentityContractError(REASON_CONTRACT_INVALID)
    if set(contract) != {
        "contract",
        "version",
        "status",
        "serialization",
        "namespaces",
        "test_vectors",
    }:
        raise IdentityContractError(REASON_CONTRACT_INVALID)
    if contract["contract"] != "qdrant-uuidv5-identity" or contract["version"] != 1:
        raise IdentityContractError(REASON_CONTRACT_INVALID)
    if type(contract["version"]) is not int or contract["status"] != "frozen":
        raise IdentityContractError(REASON_CONTRACT_INVALID)

    serialization = contract["serialization"]
    if type(serialization) is not dict or set(serialization) != {
        "algorithm",
        "namespace_bytes",
        "name_bytes",
        "trimming",
        "case_normalization",
        "preserve_exact_input_bytes",
    }:
        raise IdentityContractError(REASON_CONTRACT_INVALID)
    if (
        serialization["algorithm"] != "UUIDv5 (RFC 9562)"
        or serialization["trimming"] != "none"
        or serialization["case_normalization"] != "none"
        or serialization["preserve_exact_input_bytes"] is not True
    ):
        raise IdentityContractError(REASON_CONTRACT_INVALID)

    namespaces = contract["namespaces"]
    if type(namespaces) is not list or len(namespaces) != 2:
        raise IdentityContractError(REASON_CONTRACT_INVALID)
    parsed: dict[str, uuid.UUID] = {}
    for entry in namespaces:
        if type(entry) is not dict or set(entry) != {
            "label",
            "kind",
            "uuid",
            "name_construction",
            "canonical_input",
            "normalization",
        }:
            raise IdentityContractError(REASON_CONTRACT_INVALID)
        label = entry["label"]
        if type(label) is not str or _EXPECTED_NAMESPACE_KINDS.get(label) != entry["kind"]:
            raise IdentityContractError(REASON_CONTRACT_INVALID)
        if label in parsed or type(entry["uuid"]) is not str:
            raise IdentityContractError(REASON_CONTRACT_INVALID)
        try:
            value = uuid.UUID(entry["uuid"])
        except ValueError:
            raise IdentityContractError(REASON_CONTRACT_INVALID) from None
        if value.version != 4 or str(value) != entry["uuid"]:
            raise IdentityContractError(REASON_CONTRACT_INVALID)
        parsed[label] = value
    if set(parsed) != set(_EXPECTED_NAMESPACE_KINDS) or len(set(parsed.values())) != 2:
        raise IdentityContractError(REASON_CONTRACT_INVALID)

    vectors = contract["test_vectors"]
    if type(vectors) is not list or len(vectors) != 2:
        raise IdentityContractError(REASON_CONTRACT_INVALID)
    seen_kinds: set[str] = set()
    for vector in vectors:
        if type(vector) is not dict or set(vector) != {
            "kind",
            "namespace_label",
            "namespace_uuid",
            "name_string",
            "name_utf8_hex",
            "expected_uuidv5",
        }:
            raise IdentityContractError(REASON_CONTRACT_INVALID)
        label = vector["namespace_label"]
        if (
            type(label) is not str
            or _EXPECTED_NAMESPACE_KINDS.get(label) != vector["kind"]
            or vector["kind"] in seen_kinds
            or vector["namespace_uuid"] != str(parsed[label])
            or type(vector["name_string"]) is not str
        ):
            raise IdentityContractError(REASON_CONTRACT_INVALID)
        seen_kinds.add(vector["kind"])
        if vector["name_utf8_hex"] != vector["name_string"].encode("utf-8").hex():
            raise IdentityContractError(REASON_CONTRACT_INVALID)
        if str(uuid.uuid5(parsed[label], vector["name_string"])) != vector["expected_uuidv5"]:
            raise IdentityContractError(REASON_CONTRACT_INVALID)
    if seen_kinds != set(_EXPECTED_NAMESPACE_KINDS.values()):
        raise IdentityContractError(REASON_CONTRACT_INVALID)

    try:
        return json.loads(json.dumps(contract, allow_nan=False))
    except (TypeError, ValueError):
        raise IdentityContractError(REASON_CONTRACT_INVALID) from None


def load_identity_contract(path: str | Path | None = None) -> dict[str, Any]:
    """Load and validate the frozen identity contract, failing closed."""

    if path is None:
        contract_path = default_identity_contract_path()
    elif isinstance(path, (bytes, bytearray)):
        raise IdentityContractError(REASON_CONTRACT_UNREADABLE)
    else:
        try:
            contract_path = Path(path)
        except (TypeError, ValueError, RuntimeError):
            raise IdentityContractError(REASON_CONTRACT_UNREADABLE) from None

    try:
        raw = contract_path.read_bytes()
    except OSError:
        raise IdentityContractError(REASON_CONTRACT_UNREADABLE) from None

    try:
        contract = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise IdentityContractError(REASON_CONTRACT_INVALID) from None

    return _validate_contract_shape(contract)


def _namespaces() -> IdentityNamespaces:
    global _CACHED_NAMESPACES
    if _CACHED_NAMESPACES is None:
        contract = load_identity_contract()
        by_label = {entry["label"]: uuid.UUID(entry["uuid"]) for entry in contract["namespaces"]}
        _CACHED_NAMESPACES = IdentityNamespaces(
            report=by_label["RasidReportNamespace"],
            knowledge_base=by_label["RasidKbNamespace"],
        )
    return _CACHED_NAMESPACES


def report_point_id(report_id: object) -> uuid.UUID:
    """Return the frozen report point ID for a canonical ``reportId``."""

    if type(report_id) is not str or _REPORT_ID_RE.fullmatch(report_id) is None:
        raise IdentityInputError(REASON_INVALID_REPORT_ID)
    return uuid.uuid5(_namespaces().report, report_id)


def knowledge_base_point_id(source_id: object, record_id: object) -> uuid.UUID:
    """Return the frozen Knowledge Base point ID for exact UTF-8 inputs."""

    if type(source_id) is not str or ":" in source_id:
        raise IdentityInputError(REASON_INVALID_SOURCE_ID)
    if type(record_id) is not str:
        raise IdentityInputError(REASON_INVALID_RECORD_ID)
    return uuid.uuid5(_namespaces().knowledge_base, f"{source_id}:{record_id}")


__all__ = [
    "REASON_CONTRACT_INVALID",
    "REASON_CONTRACT_UNREADABLE",
    "REASON_INVALID_RECORD_ID",
    "REASON_INVALID_REPORT_ID",
    "REASON_INVALID_SOURCE_ID",
    "IdentityContractError",
    "IdentityInputError",
    "IdentityNamespaces",
    "default_identity_contract_path",
    "knowledge_base_point_id",
    "load_identity_contract",
    "report_point_id",
]
