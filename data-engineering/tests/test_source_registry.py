"""DE-T-020 slice 1: registry record definition and field validation.

Standard library only (unittest). Fixtures are small synthetic records;
no real source text or data is used.
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pii.loader import load_patterns  # noqa: E402
import sources  # noqa: E402
from sources.registry import (  # noqa: E402
    FIELD_MEANINGS,
    REGISTRY_SCHEMA_VERSION,
    SOURCE_FIELDS,
    RegistryError,
    default_patterns_path,
    load_current_patterns_version,
    validate_record,
)


def complete_record() -> dict:
    """A structurally complete synthetic record (no real source)."""
    return {
        "sourceId": "synthetic-fixture-001",
        "sourceName": "Synthetic Fixture Source",
        "sourceUrl": "https://example.invalid/source",
        "license": {
            "name": "Fixture Licence",
            "allowsUse": True,
            "evidenceRef": "fixture:licence-text",
        },
        "attribution": {
            "required": True,
            "satisfied": True,
            "evidenceRef": "fixture:attribution",
        },
        "version": "1.0.0",
        "provenance": {
            "documented": True,
            "origin": "human_arabic_original",
            "evidenceRef": "fixture:provenance",
        },
        "language": "ar",
        "quality": {
            "assessed": True,
            "suitable": True,
            "evidenceRef": "fixture:quality",
        },
        "collectionDate": "2026-12-23",
        "status": "PENDING_VERIFICATION",
        "approvalEvidence": "fixture:approval",
        "scrubStatus": {
            "result": "passed",
            "patternsVersion": load_current_patterns_version(),
        },
    }


class FieldDefinitionTests(unittest.TestCase):
    def test_fields_match_design_section5(self) -> None:
        self.assertEqual(
            SOURCE_FIELDS,
            (
                "sourceId", "sourceName", "sourceUrl", "license", "attribution",
                "version", "provenance", "language", "quality", "collectionDate",
                "status", "approvalEvidence", "scrubStatus",
            ),
        )
        self.assertEqual(set(FIELD_MEANINGS), set(SOURCE_FIELDS))
        self.assertTrue(all(m.strip() for m in FIELD_MEANINGS.values()))

    def test_complete_record_is_valid(self) -> None:
        self.assertEqual(validate_record(complete_record()), ())


class ValidationTests(unittest.TestCase):
    def assert_has_error(self, record: object, needle: str) -> None:
        errors = validate_record(record)
        self.assertTrue(
            any(needle in e for e in errors),
            f"expected error containing {needle!r}, got {errors}",
        )

    def test_missing_top_level_field(self) -> None:
        rec = complete_record()
        del rec["provenance"]
        self.assert_has_error(rec, "missing field")

    def test_unknown_top_level_field(self) -> None:
        rec = complete_record()
        rec["inventedField"] = "x"
        self.assert_has_error(rec, "unknown field")

    def test_non_object_record(self) -> None:
        self.assert_has_error(["not", "a", "dict"], "expected an object")

    def test_empty_identity_strings(self) -> None:
        for field in ("sourceId", "sourceName", "sourceUrl", "version"):
            rec = complete_record()
            rec[field] = "  "
            self.assert_has_error(rec, field)

    def test_wrong_bool_types(self) -> None:
        rec = complete_record()
        rec["license"]["allowsUse"] = "yes"
        self.assert_has_error(rec, "license.allowsUse")
        rec = complete_record()
        rec["quality"]["assessed"] = "yes"
        self.assert_has_error(rec, "quality.assessed")

    def test_invalid_status_enum(self) -> None:
        rec = complete_record()
        rec["status"] = "MAYBE"
        self.assert_has_error(rec, "status")

    def test_invalid_origin_enum(self) -> None:
        rec = complete_record()
        rec["provenance"]["origin"] = "synthetic"
        self.assert_has_error(rec, "provenance.origin")

    def test_invalid_scrub_result_enum(self) -> None:
        rec = complete_record()
        rec["scrubStatus"]["result"] = "done"
        self.assert_has_error(rec, "scrubStatus.result")

    def test_invalid_collection_date(self) -> None:
        rec = complete_record()
        rec["collectionDate"] = "23/12/2026"
        self.assert_has_error(rec, "collectionDate")

    def test_subobject_missing_and_unknown_keys(self) -> None:
        rec = complete_record()
        del rec["license"]["name"]
        self.assert_has_error(rec, "license: missing")
        rec = complete_record()
        rec["quality"]["extra"] = True
        self.assert_has_error(rec, "quality: unknown")

    def test_subobject_wrong_type(self) -> None:
        rec = complete_record()
        rec["provenance"] = "somewhere"
        self.assert_has_error(rec, "provenance: expected an object")


class UnhashableEnumValueTests(unittest.TestCase):
    """Regression: unhashable enum values must yield errors, never TypeError."""

    def assert_enum_error(self, record: dict, needle: str) -> None:
        errors = validate_record(record)  # must not raise
        self.assertTrue(
            any(needle in e for e in errors),
            f"expected error containing {needle!r}, got {errors}",
        )

    def test_unhashable_status_values(self) -> None:
        for bad in ([], {}):
            rec = complete_record()
            rec["status"] = bad
            self.assert_enum_error(rec, "status")

    def test_unhashable_origin_values(self) -> None:
        for bad in ([], {}):
            rec = complete_record()
            rec["provenance"]["origin"] = bad
            self.assert_enum_error(rec, "provenance.origin")

    def test_unhashable_scrub_result_values(self) -> None:
        for bad in ([], {}):
            rec = complete_record()
            rec["scrubStatus"]["result"] = bad
            self.assert_enum_error(rec, "scrubStatus.result")


class RegistrySchemaVersionTests(unittest.TestCase):
    def test_schema_version_constant_value(self) -> None:
        self.assertEqual(REGISTRY_SCHEMA_VERSION, "1.0.0")

    def test_schema_version_accessible_via_package(self) -> None:
        self.assertIs(sources.REGISTRY_SCHEMA_VERSION, REGISTRY_SCHEMA_VERSION)

    def test_schema_version_is_not_a_record_field(self) -> None:
        # The schema version versions the registry definition as a whole;
        # it is not stored per record and must not be confused with the
        # per-record `version` field (the candidate source's own version).
        self.assertNotIn("registrySchemaVersion", SOURCE_FIELDS)
        self.assertNotIn("registrySchemaVersion", complete_record())
        rec = complete_record()
        rec["version"] = "9.9.9-fixture-source"
        self.assertEqual(validate_record(rec), ())
        self.assertEqual(REGISTRY_SCHEMA_VERSION, "1.0.0")
        self.assertEqual(rec["version"], "9.9.9-fixture-source")


class NonStringKeyTests(unittest.TestCase):
    """Regression: non-string dict keys must yield errors, never TypeError."""

    def assert_key_error(self, record: dict, needle: str) -> None:
        errors = validate_record(record)  # must not raise
        self.assertTrue(
            any(needle in e for e in errors),
            f"expected error containing {needle!r}, got {errors}",
        )

    def test_numeric_top_level_key(self) -> None:
        rec = complete_record()
        rec[1] = "unexpected"
        self.assert_key_error(rec, "record: non-string key")

    def test_non_string_key_inside_license(self) -> None:
        rec = complete_record()
        rec["license"][2] = "unexpected"
        self.assert_key_error(rec, "license: non-string key")

    def test_mixed_string_and_non_string_keys(self) -> None:
        rec = complete_record()
        rec["unknownField"] = "x"
        rec[3] = "y"
        rec["license"]["extra"] = "x"
        rec["license"][4] = "y"
        errors = validate_record(rec)  # must not raise on mixed-type sorting
        self.assertTrue(any("record: non-string key" in e for e in errors))
        self.assertTrue(any("record: unknown field" in e for e in errors))
        self.assertTrue(any("license: non-string key" in e for e in errors))
        self.assertTrue(any("license: unknown key" in e for e in errors))


class DateFormatTests(unittest.TestCase):
    def test_valid_yyyy_mm_dd_accepted_by_validation(self) -> None:
        rec = complete_record()
        rec["collectionDate"] = "2026-12-24"
        self.assertEqual(validate_record(rec), ())

    def test_non_yyyy_mm_dd_forms_rejected(self) -> None:
        for bad in ("20261224", "2026-W52-4", "2026-2-4"):
            rec = complete_record()
            rec["collectionDate"] = bad
            errors = validate_record(rec)
            self.assertTrue(
                any("collectionDate" in e for e in errors),
                f"expected collectionDate error for {bad!r}, got {errors}",
            )

    def test_impossible_calendar_date_rejected(self) -> None:
        rec = complete_record()
        rec["collectionDate"] = "2026-02-30"
        errors = validate_record(rec)
        self.assertTrue(any("collectionDate" in e for e in errors))


class PatternsVersionTests(unittest.TestCase):
    def test_version_matches_pii_contract_loader(self) -> None:
        # The gate version comes from the live PII contract, never assumed.
        self.assertEqual(
            load_current_patterns_version(),
            load_patterns(default_patterns_path()).version,
        )
        self.assertTrue(load_current_patterns_version().strip())

    def test_version_read_from_given_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "patterns.json"
            path.write_text(json.dumps({"version": "9.9.9-fixture"}), encoding="utf-8")
            self.assertEqual(load_current_patterns_version(path), "9.9.9-fixture")

    def test_missing_file_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RegistryError):
                load_current_patterns_version(Path(tmp) / "absent.json")

    def test_invalid_version_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "patterns.json"
            path.write_text(json.dumps({"version": ""}), encoding="utf-8")
            with self.assertRaises(RegistryError):
                load_current_patterns_version(path)


if __name__ == "__main__":
    unittest.main()
