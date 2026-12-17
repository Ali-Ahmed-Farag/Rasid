"""Validate retrieval payloads using an explicitly supplied DE schema."""

import json
from pathlib import Path

from jsonschema import validators
from referencing import Registry

from rasid_ai.retrieval_vectors import RetrievalValidationError


REQUIRED_PAYLOAD_FIELDS = frozenset({
    "sourceType", "title", "url", "text", "category",
    "sourceName", "license", "datasetVersion", "ingestedAt",
})


class RetrievalPayloadContract:
    """Load a local JSON Schema without selecting inferred field types.

    This baseline requires a declared supported JSON Schema dialect.
    External schema references are unsupported and are never downloaded.
    Format annotations are not enforced here; timestamp format/TZ remains
    pending the shared DE contract.
    """

    def __init__(self, path: Path):
        failed = False
        try:
            schema = json.loads(path.read_text(encoding="utf-8"))
            if type(schema) is not dict or not isinstance(schema.get("$schema"), str):
                raise ValueError("An explicit schema dialect is required.")

            validator_class = validators.validator_for(schema, default=None)
            if validator_class is None:
                raise ValueError("Unsupported schema dialect.")
            validator_class.check_schema(schema)

            def check_references(value):
                if isinstance(value, dict):
                    for keyword in ("$ref", "$dynamicRef", "$recursiveRef"):
                        if keyword in value:
                            reference = value[keyword]
                            if not isinstance(reference, str) or not reference.startswith("#"):
                                raise ValueError("External references are unsupported.")
                    for item in value.values():
                        check_references(item)
                elif isinstance(value, list):
                    for item in value:
                        check_references(item)

            check_references(schema)
            self._validator = validator_class(schema, registry=Registry())
        except Exception:
            failed = True

        if failed:
            raise RetrievalValidationError() from None

    def validate(self, payload: dict) -> dict:
        """Return a detached payload only after required-field/schema checks."""
        failed = False
        result = None
        try:
            if type(payload) is not dict:
                raise ValueError("Invalid payload.")
            if not REQUIRED_PAYLOAD_FIELDS.issubset(payload):
                raise ValueError("Missing established payload fields.")

            result = json.loads(json.dumps(payload, allow_nan=False))
            self._validator.validate(result)
        except Exception:
            failed = True

        if failed:
            raise RetrievalValidationError() from None
        return result
