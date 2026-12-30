"""Strict validator for the DE Qdrant payload schema.

This module mirrors the structural rules in
``contracts/qdrant/payload-schema.json`` using the Python standard library.
The schema encodes C-DE-14, which Data Science has approved as a shared
contract; the Data Science Independent Artifact Review of the published
artifacts remains pending, and X-12 remains open. In particular, the
three-value non-null category enum and ``additionalProperties:false``
strictness are part of the approved structural Decision Freeze.

Decision 29 additionally requires ``url`` to be null for ``ModelAnalysis``
and ``UserReports``. Beyond the schema structure, this validator
enforces the approved Decision Freeze constraints represented in the
schema (title/URL lengths, datasetVersion pattern, ingestedAt UTC shape
and calendar validity, the exact UserReports title, and conservative
public-URL syntax checks). Public-URL checks are purely syntactic: they
perform no DNS resolution or network access and do not prove reachability
or non-maliciousness. This module invents no additional URL policy,
timestamp format, dataset-version pattern, point IDs, or UUID namespaces,
and imports no Qdrant client.
"""

from __future__ import annotations

import ipaddress
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SUPPORTED_SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"
URL_NULL_SOURCE_TYPES = frozenset({"ModelAnalysis", "UserReports"})
_SUPPORTED_TYPES = frozenset({"string", "null"})

REASON_SCHEMA_UNREADABLE = "SCHEMA_UNREADABLE"
REASON_SCHEMA_INVALID = "SCHEMA_INVALID"
REASON_NOT_OBJECT = "NOT_OBJECT"
REASON_MISSING_FIELD = "MISSING_FIELD"
REASON_ADDITIONAL_FIELD = "ADDITIONAL_FIELD"
REASON_INVALID_TYPE = "INVALID_TYPE"
REASON_INVALID_ENUM = "INVALID_ENUM"
REASON_URL_NOT_NULL = "URL_NOT_NULL"
REASON_TOO_LONG = "TOO_LONG"
REASON_INVALID_FORMAT = "INVALID_FORMAT"
REASON_INVALID_URL = "INVALID_URL"

_DEFAULT_SCHEMA_CACHE: dict[str, Any] | None = None


class PayloadSchemaError(ValueError):
    """The payload schema could not be loaded or is unsupported."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class PayloadValidationError(ValueError):
    """A payload does not satisfy the payload schema."""

    def __init__(self, reason: str, field: str | None = None) -> None:
        self.reason = reason
        self.field = field
        super().__init__(reason if field is None else f"{reason}: {field}")


def default_schema_path() -> Path:
    """Return the fixed DE-owned schema path relative to this module."""

    return Path(__file__).resolve().parent.parent / "contracts" / "qdrant" / "payload-schema.json"


def _validate_constraint_subschema(subschema: object) -> None:
    if type(subschema) is not dict or not set(subschema) <= {
        "type",
        "enum",
        "const",
        "minLength",
        "maxLength",
        "pattern",
    }:
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    if "type" in subschema:
        declared = subschema["type"]
        declared_types = (declared,) if type(declared) is str else tuple(declared) if type(declared) is list and declared else ()
        if (
            not declared_types
            or any(type(item) is not str for item in declared_types)
            or not set(declared_types) <= _SUPPORTED_TYPES
        ):
            raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    if "const" in subschema and type(subschema["const"]) is not str:
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    if "enum" in subschema:
        enum_values = subschema["enum"]
        if (
            type(enum_values) is not list
            or not enum_values
            or any(type(item) is not str for item in enum_values)
            or len(set(enum_values)) != len(enum_values)
        ):
            raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    for key in ("minLength", "maxLength"):
        if key in subschema and (type(subschema[key]) is not int or subschema[key] < 0):
            raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    if (
        "minLength" in subschema
        and "maxLength" in subschema
        and subschema["minLength"] > subschema["maxLength"]
    ):
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    if "pattern" in subschema:
        if type(subschema["pattern"]) is not str:
            raise PayloadSchemaError(REASON_SCHEMA_INVALID)
        try:
            re.compile(subschema["pattern"])
        except re.error:
            raise PayloadSchemaError(REASON_SCHEMA_INVALID) from None


def _validate_allof_shape(schema: dict[str, Any], required_fields: set[str]) -> None:
    if "allOf" not in schema:
        return
    allof = schema["allOf"]
    if type(allof) is not list or not allof:
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    for entry in allof:
        if type(entry) is not dict:
            raise PayloadSchemaError(REASON_SCHEMA_INVALID)
        if set(entry) == {"properties"}:
            properties = entry["properties"]
            if type(properties) is not dict or not set(properties) <= required_fields:
                raise PayloadSchemaError(REASON_SCHEMA_INVALID)
            for subschema in properties.values():
                _validate_constraint_subschema(subschema)
        elif set(entry) == {"if", "then"}:
            condition = entry["if"]
            outcome = entry["then"]
            if type(condition) is not dict or set(condition) != {"properties", "required"}:
                raise PayloadSchemaError(REASON_SCHEMA_INVALID)
            if condition.get("required") != ["sourceType"]:
                raise PayloadSchemaError(REASON_SCHEMA_INVALID)
            condition_properties = condition["properties"]
            if type(condition_properties) is not dict or set(condition_properties) != {"sourceType"}:
                raise PayloadSchemaError(REASON_SCHEMA_INVALID)
            source_subschema = condition_properties["sourceType"]
            if type(source_subschema) is not dict or len(set(source_subschema) & {"const", "enum"}) != 1:
                raise PayloadSchemaError(REASON_SCHEMA_INVALID)
            if "const" in source_subschema and type(source_subschema["const"]) is not str:
                raise PayloadSchemaError(REASON_SCHEMA_INVALID)
            if "enum" in source_subschema:
                enum_values = source_subschema["enum"]
                if (
                    type(enum_values) is not list
                    or not enum_values
                    or any(type(item) is not str for item in enum_values)
                    or len(set(enum_values)) != len(enum_values)
                ):
                    raise PayloadSchemaError(REASON_SCHEMA_INVALID)
            if type(outcome) is not dict or set(outcome) != {"properties"}:
                raise PayloadSchemaError(REASON_SCHEMA_INVALID)
            properties = outcome["properties"]
            if type(properties) is not dict or not properties or not set(properties) <= required_fields:
                raise PayloadSchemaError(REASON_SCHEMA_INVALID)
            for subschema in properties.values():
                _validate_constraint_subschema(subschema)
        else:
            raise PayloadSchemaError(REASON_SCHEMA_INVALID)


def _validate_schema_shape(schema: object) -> dict[str, Any]:
    if type(schema) is not dict:
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    if schema.get("$schema") != SUPPORTED_SCHEMA_DIALECT:
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    if schema.get("type") != "object":
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)
    if schema.get("additionalProperties") is not False:
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)

    required = schema.get("required")
    if (
        type(required) is not list
        or not required
        or any(type(field) is not str or not field for field in required)
        or len(set(required)) != len(required)
    ):
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)

    properties = schema.get("properties")
    if type(properties) is not dict or set(properties) != set(required):
        raise PayloadSchemaError(REASON_SCHEMA_INVALID)

    for subschema in properties.values():
        if type(subschema) is not dict or not set(subschema) <= {"type", "enum"}:
            raise PayloadSchemaError(REASON_SCHEMA_INVALID)
        declared_type = subschema.get("type")
        if type(declared_type) is str:
            declared_types = (declared_type,)
        elif type(declared_type) is list and declared_type:
            declared_types = tuple(declared_type)
        else:
            raise PayloadSchemaError(REASON_SCHEMA_INVALID)
        if any(type(item) is not str for item in declared_types) or not set(
            declared_types
        ) <= _SUPPORTED_TYPES:
            raise PayloadSchemaError(REASON_SCHEMA_INVALID)
        if "enum" in subschema:
            enum_values = subschema["enum"]
            if (
                type(enum_values) is not list
                or not enum_values
                or any(type(item) is not str for item in enum_values)
                or len(set(enum_values)) != len(enum_values)
            ):
                raise PayloadSchemaError(REASON_SCHEMA_INVALID)

    _validate_allof_shape(schema, set(required))

    try:
        return json.loads(json.dumps(schema, allow_nan=False))
    except (TypeError, ValueError):
        raise PayloadSchemaError(REASON_SCHEMA_INVALID) from None


def load_payload_schema(path: str | Path | None = None) -> dict[str, Any]:
    """Load and shape-check the payload schema, failing closed."""

    if path is None:
        schema_path = default_schema_path()
    elif isinstance(path, (bytes, bytearray)):
        raise PayloadSchemaError(REASON_SCHEMA_UNREADABLE)
    else:
        try:
            schema_path = Path(path)
        except (TypeError, ValueError, RuntimeError):
            raise PayloadSchemaError(REASON_SCHEMA_UNREADABLE) from None

    try:
        raw = schema_path.read_bytes()
    except OSError:
        raise PayloadSchemaError(REASON_SCHEMA_UNREADABLE) from None

    try:
        schema = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise PayloadSchemaError(REASON_SCHEMA_INVALID) from None

    return _validate_schema_shape(schema)


def _matches_type(value: object, declared_type: str) -> bool:
    if declared_type == "string":
        return type(value) is str
    if declared_type == "null":
        return value is None
    return False


def _pattern_matches(pattern: str, value: str) -> bool:
    compiled = re.compile(pattern)
    if pattern.startswith("^") and pattern.endswith("$"):
        return compiled.fullmatch(value) is not None
    return compiled.search(value) is not None


def _extract_constraints(
    schema: dict[str, Any],
) -> tuple[dict[str, list[dict[str, Any]]], list[tuple[frozenset[str], str, dict[str, Any]]]]:
    global_constraints: dict[str, list[dict[str, Any]]] = {}
    conditionals: list[tuple[frozenset[str], str, dict[str, Any]]] = []
    for entry in schema.get("allOf", []):
        if set(entry) == {"properties"}:
            for field, subschema in entry["properties"].items():
                global_constraints.setdefault(field, []).append(subschema)
        else:
            source_subschema = entry["if"]["properties"]["sourceType"]
            if "const" in source_subschema:
                source_types = frozenset({source_subschema["const"]})
            else:
                source_types = frozenset(source_subschema["enum"])
            for field, subschema in entry["then"]["properties"].items():
                conditionals.append((source_types, field, subschema))
    return global_constraints, conditionals


def _apply_constraint(
    field: str,
    value: object,
    subschema: dict[str, Any],
    *,
    min_length_reason: str,
) -> None:
    if "const" in subschema and value != subschema["const"]:
        raise PayloadValidationError(REASON_INVALID_FORMAT, field)
    if "type" in subschema:
        declared = subschema["type"]
        declared_types = (declared,) if type(declared) is str else tuple(declared)
        if not any(_matches_type(value, declared_type) for declared_type in declared_types):
            raise PayloadValidationError(
                REASON_INVALID_URL if field == "url" else REASON_INVALID_TYPE,
                field,
            )
    if type(value) is str:
        if "maxLength" in subschema and len(value) > subschema["maxLength"]:
            raise PayloadValidationError(REASON_TOO_LONG, field)
        if "minLength" in subschema and len(value) < subschema["minLength"]:
            raise PayloadValidationError(min_length_reason, field)
        if "pattern" in subschema and not _pattern_matches(subschema["pattern"], value):
            raise PayloadValidationError(
                REASON_INVALID_URL if field == "url" else REASON_INVALID_FORMAT,
                field,
            )
    if "enum" in subschema and value not in subschema["enum"]:
        raise PayloadValidationError(REASON_INVALID_ENUM, field)


def _is_valid_ingested_at(value: object) -> bool:
    if type(value) is not str or len(value) != 20:
        return False
    if (
        value[4] != "-"
        or value[7] != "-"
        or value[10] != "T"
        or value[13] != ":"
        or value[16] != ":"
        or value[19] != "Z"
    ):
        return False
    try:
        datetime(
            int(value[0:4]),
            int(value[5:7]),
            int(value[8:10]),
            int(value[11:13]),
            int(value[14:16]),
            int(value[17:19]),
        )
    except (ValueError, IndexError):
        return False
    return True


def _validate_public_url(value: str) -> None:
    def invalid() -> None:
        raise PayloadValidationError(REASON_INVALID_URL, "url")

    if len(value) > 2048:
        raise PayloadValidationError(REASON_TOO_LONG, "url")
    if "\\" in value:
        invalid()
    if any(character.isspace() for character in value):
        invalid()
    if any(ord(character) <= 32 or ord(character) == 127 for character in value):
        invalid()
    try:
        parts = urlsplit(value)
        port = parts.port
        hostname = parts.hostname
    except ValueError:
        invalid()
    if port is not None and not 1 <= port <= 65535:
        invalid()
    if parts.scheme.lower() not in {"http", "https"}:
        invalid()
    if not hostname:
        invalid()
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        invalid()

    host = hostname.lower()
    if host == "localhost" or host.endswith(".localhost"):
        invalid()
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None:
        mapped = getattr(address, "ipv4_mapped", None)
        if mapped is not None:
            address = mapped
        if not address.is_global:
            invalid()
        return

    if "." not in host:
        invalid()
    labels = host.split(".")
    for label in labels:
        if (
            not 1 <= len(label) <= 63
            or label.startswith("-")
            or label.endswith("-")
            or re.fullmatch(r"[a-z0-9-]+", label) is None
        ):
            invalid()
    top_label = labels[-1]
    if len(top_label) < 2 or top_label.isdigit():
        invalid()


def _cached_default_schema() -> dict[str, Any]:
    global _DEFAULT_SCHEMA_CACHE
    if _DEFAULT_SCHEMA_CACHE is None:
        _DEFAULT_SCHEMA_CACHE = load_payload_schema()
    return _DEFAULT_SCHEMA_CACHE


def validate_payload(
    payload: object,
    schema: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate ``payload`` against the schema and return a detached copy.

    The returned copy contains only the schema's required fields, in schema
    order. Errors carry stable reason codes and never echo payload values.
    """

    validated_schema = _cached_default_schema() if schema is None else _validate_schema_shape(schema)

    if type(payload) is not dict:
        raise PayloadValidationError(REASON_NOT_OBJECT)

    required = validated_schema["required"]
    properties = validated_schema["properties"]

    for field in required:
        if field not in payload:
            raise PayloadValidationError(REASON_MISSING_FIELD, field)

    additional = [key for key in payload if key not in properties]
    if additional:
        additional_field = sorted(additional, key=lambda item: str(item))[0]
        raise PayloadValidationError(
            REASON_ADDITIONAL_FIELD,
            additional_field if type(additional_field) is str else None,
        )

    for field in required:
        subschema = properties[field]
        declared = subschema["type"]
        declared_types = (declared,) if type(declared) is str else tuple(declared)
        value = payload[field]
        if not any(_matches_type(value, declared_type) for declared_type in declared_types):
            raise PayloadValidationError(REASON_INVALID_TYPE, field)
        enum_values = subschema.get("enum")
        if enum_values is not None and value not in enum_values:
            raise PayloadValidationError(REASON_INVALID_ENUM, field)

    if (
        payload["sourceType"] in URL_NULL_SOURCE_TYPES
        and payload["url"] is not None
    ):
        raise PayloadValidationError(REASON_URL_NOT_NULL, "url")

    if not payload["title"].strip():
        raise PayloadValidationError(REASON_INVALID_FORMAT, "title")

    if payload["sourceType"] in {"FactCheck", "KnowledgeBase"} and payload["url"] == "":
        raise PayloadValidationError(REASON_INVALID_URL, "url")

    global_constraints, conditionals = _extract_constraints(validated_schema)
    for field in required:
        value = payload[field]
        for subschema in global_constraints.get(field, []):
            _apply_constraint(field, value, subschema, min_length_reason=REASON_INVALID_FORMAT)
        if field == "ingestedAt" and not _is_valid_ingested_at(value):
            raise PayloadValidationError(REASON_INVALID_FORMAT, field)

    for source_types, field, subschema in conditionals:
        if payload["sourceType"] not in source_types:
            continue
        if field == "url" and payload["sourceType"] in URL_NULL_SOURCE_TYPES:
            continue
        _apply_constraint(
            field,
            payload[field],
            subschema,
            min_length_reason=REASON_INVALID_URL if field == "url" else REASON_INVALID_FORMAT,
        )

    if (
        payload["sourceType"] in {"ThreatFeed", "FactCheck", "KnowledgeBase"}
        and payload["url"] is not None
    ):
        _validate_public_url(payload["url"])

    return {field: payload[field] for field in required}


__all__ = [
    "REASON_ADDITIONAL_FIELD",
    "REASON_INVALID_ENUM",
    "REASON_INVALID_TYPE",
    "REASON_MISSING_FIELD",
    "REASON_NOT_OBJECT",
    "REASON_SCHEMA_INVALID",
    "REASON_SCHEMA_UNREADABLE",
    "REASON_URL_NOT_NULL",
    "REASON_TOO_LONG",
    "REASON_INVALID_FORMAT",
    "REASON_INVALID_URL",
    "SUPPORTED_SCHEMA_DIALECT",
    "URL_NULL_SOURCE_TYPES",
    "PayloadSchemaError",
    "PayloadValidationError",
    "default_schema_path",
    "load_payload_schema",
    "validate_payload",
]
