"""Strict local validator for the draft DE Qdrant payload schema.

This module is a local DE draft validator only. It mirrors the structural
rules in ``contracts/qdrant/payload-schema.json`` using the Python standard
library; it is not an approved shared production contract. The schema
encodes the C-DE-14 proposal (`B1_PROPOSED_PENDING_TEAM_REVIEW`): in
particular, the three-value non-null category enum and
``additionalProperties:false`` strictness remain local proposals pending
owner approval.

Decision 29 additionally requires ``url`` to be null for ``ModelAnalysis``
and ``UserReports``; that is the only semantic rule enforced here beyond
the draft schema structure. This module deliberately does not invent a URL
policy, the exact generic UserReports title text, a timestamp format, a
dataset-version pattern, point IDs, or UUID namespaces. It performs no
network access and imports no Qdrant client.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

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


class PayloadSchemaError(ValueError):
    """The draft payload schema could not be loaded or is unsupported."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class PayloadValidationError(ValueError):
    """A payload does not satisfy the draft payload schema."""

    def __init__(self, reason: str, field: str | None = None) -> None:
        self.reason = reason
        self.field = field
        super().__init__(reason if field is None else f"{reason}: {field}")


def default_schema_path() -> Path:
    """Return the fixed DE-owned draft schema path relative to this module."""

    return Path(__file__).resolve().parent.parent / "contracts" / "qdrant" / "payload-schema.json"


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

    try:
        return json.loads(json.dumps(schema, allow_nan=False))
    except (TypeError, ValueError):
        raise PayloadSchemaError(REASON_SCHEMA_INVALID) from None


def load_payload_schema(path: str | Path | None = None) -> dict[str, Any]:
    """Load and shape-check the draft payload schema, failing closed."""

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


def validate_payload(
    payload: object,
    schema: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate ``payload`` against the draft schema and return a detached copy.

    The returned copy contains only the schema's required fields, in schema
    order. Errors carry stable reason codes and never echo payload values.
    """

    validated_schema = load_payload_schema() if schema is None else _validate_schema_shape(schema)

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
    "SUPPORTED_SCHEMA_DIALECT",
    "URL_NULL_SOURCE_TYPES",
    "PayloadSchemaError",
    "PayloadValidationError",
    "default_schema_path",
    "load_payload_schema",
    "validate_payload",
]
