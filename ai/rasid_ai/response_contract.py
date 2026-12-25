"""Validate responses against explicit versioned contracts."""

import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from rasid_ai.errors import ServiceError
from rasid_ai.final_agents import validate_final_agents
from rasid_ai.output_text import validate_display_text


CONTRACT_URI = "urn:rasid:runtime:openapi"


def _check_contract_schemas(document, registry):
    """Reject invalid component schemas and unresolved local references."""
    schemas = document["components"]["schemas"]
    if not isinstance(schemas, dict):
        raise ValueError("Invalid component schemas.")
    for name in ("Source", "TextLinkResult", "ImageResult"):
        if name not in schemas:
            raise ValueError("Missing response schema.")

    def check_references(value):
        if isinstance(value, dict):
            if "$ref" in value:
                reference = value["$ref"]
                if not isinstance(reference, str) or not reference.startswith("#/"):
                    raise ValueError("Unsupported schema reference.")
                registry.resolver().lookup(CONTRACT_URI + reference)
            for item in value.values():
                check_references(item)
        elif isinstance(value, list):
            for item in value:
                check_references(item)

    for schema in schemas.values():
        Draft202012Validator.check_schema(schema)
        check_references(schema)


class ResponseContract:
    """Load current-contract schemas without retaining responses."""

    _contract_version = "1.0.0"

    def _validate_explanations(self, result):
        validate_display_text(result["summary"])
        for reason in result["reasons"]:
            validate_display_text(reason)

    def __init__(self, path: Path):
        failed = False
        try:
            document = yaml.safe_load(path.read_text(encoding="utf-8"))
            if document["info"]["version"] != self._contract_version:
                raise ValueError("Unsupported contract version.")

            registry = Registry().with_resource(
                CONTRACT_URI,
                Resource.from_contents(
                    document, default_specification=DRAFT202012
                ),
            )
            _check_contract_schemas(document, registry)
            self._source_validator = Draft202012Validator(
                {"$ref": CONTRACT_URI + "#/components/schemas/Source"},
                registry=registry,
                format_checker=FormatChecker(),
            )
            self._validators = {}
            for input_type, schema_name in (
                ("text", "TextLinkResult"),
                ("link", "TextLinkResult"),
                ("image", "ImageResult"),
            ):
                self._validators[input_type] = Draft202012Validator(
                    {"$ref": CONTRACT_URI + "#/components/schemas/" + schema_name},
                    registry=registry,
                    format_checker=FormatChecker(),
                )
        except Exception:
            failed = True

        if failed:
            raise ServiceError("internal_error") from None

    def validate(self, payload: dict, *, input_type: str) -> dict:
        """Return a detached JSON copy only after route-specific validation."""
        failed = False
        result = None
        try:
            if type(payload) is not dict or input_type not in self._validators:
                raise ValueError("Invalid response input.")
            validate_final_agents(payload.get("agents"))
            # Reject NaN/Infinity and non-JSON values before schema validation.
            result = json.loads(json.dumps(payload, allow_nan=False))
            self._validators[input_type].validate(result)
            self._validate_explanations(result)
            for source in result["sources"]:
                validate_display_text(source["title"])
        except Exception:
            failed = True

        if failed:
            raise ServiceError("internal_error") from None
        return result

    def validate_source(self, source: dict) -> dict:
        """Validate and detach one source without retaining its content."""
        failed = False
        result = None
        try:
            if type(source) is not dict:
                raise ValueError("Invalid source.")
            result = json.loads(json.dumps(source, allow_nan=False))
            self._source_validator.validate(result)
            validate_display_text(result["title"])
        except Exception:
            failed = True

        if failed:
            raise ServiceError("internal_error") from None
        return result


class BilingualDraftResponseContract(ResponseContract):
    """Explicit inactive bilingual contract for offline measurement."""

    _contract_version = "1.1.0-draft"

    def _validate_explanations(self, result):
        for value in (result["summary"], *result["reasons"]):
            if type(value) is not dict or set(value) != {"ar", "en"}:
                raise ValueError("Invalid bilingual explanation.")

            for language in ("ar", "en"):
                validate_display_text(value[language])
