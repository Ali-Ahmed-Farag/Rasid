"""DE-T-060 Unit 2: Qdrant payload validator tests.

The validator enforces the approved Decision Freeze as represented in the
DE-owned schema (C-DE-14, approved by Data Science as a shared contract;
Independent Artifact Review and X-12 remain pending/open). These synthetic
tests do not establish public reachability or safety of any URL, or any
UUID namespace.
"""

from __future__ import annotations

import copy
import statistics
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qdrant.payload import (  # noqa: E402
    REASON_ADDITIONAL_FIELD,
    REASON_INVALID_ENUM,
    REASON_INVALID_FORMAT,
    REASON_INVALID_TYPE,
    REASON_INVALID_URL,
    REASON_MISSING_FIELD,
    REASON_NOT_OBJECT,
    REASON_SCHEMA_INVALID,
    REASON_SCHEMA_UNREADABLE,
    REASON_TOO_LONG,
    REASON_URL_NOT_NULL,
    PayloadSchemaError,
    PayloadValidationError,
    default_schema_path,
    load_payload_schema,
    validate_payload,
)

DATA_ENGINEERING = Path(__file__).resolve().parent.parent
PAYLOAD_MODULE = DATA_ENGINEERING / "qdrant" / "payload.py"


def valid_payload(source_type: str) -> dict:
    urls = {
        "ThreatFeed": "https://example.org/threat-source",
        "FactCheck": "https://example.org/fact-check",
        "KnowledgeBase": "https://example.org/knowledge",
        "UserReports": None,
        "ModelAnalysis": None,
    }
    titles = {
        "ThreatFeed": "Synthetic threat title",
        "FactCheck": "Synthetic fact-check title",
        "KnowledgeBase": "Synthetic knowledge title",
        "UserReports": "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها",
        "ModelAnalysis": "Synthetic model title",
    }
    return {
        "sourceType": source_type,
        "title": titles[source_type],
        "url": urls[source_type],
        "text": "Synthetic payload text fixture.",
        "category": "Scam",
        "sourceName": "Synthetic Source",
        "license": "Synthetic License Fixture",
        "datasetVersion": "synthetic-v1",
        "ingestedAt": "2026-12-26T00:00:00Z",
    }


class ValidPayloadTests(unittest.TestCase):
    def test_each_source_type_fixture_is_accepted(self) -> None:
        for source_type in (
            "ThreatFeed",
            "FactCheck",
            "KnowledgeBase",
            "UserReports",
            "ModelAnalysis",
        ):
            with self.subTest(sourceType=source_type):
                payload = valid_payload(source_type)
                result = validate_payload(payload)
                self.assertEqual(result, payload)

    def test_valid_result_is_detached_copy(self) -> None:
        payload = valid_payload("FactCheck")
        result = validate_payload(payload)

        result["title"] = "Changed after validation"

        self.assertIsNot(result, payload)
        self.assertEqual(payload["title"], "Synthetic fact-check title")


class InvalidPayloadTests(unittest.TestCase):
    def assert_invalid(self, payload, reason: str, field: str | None = None) -> None:
        with self.assertRaises(PayloadValidationError) as caught:
            validate_payload(payload)
        self.assertEqual(caught.exception.reason, reason)
        self.assertEqual(caught.exception.field, field)

    def test_non_object_payload_is_rejected(self) -> None:
        self.assert_invalid(["not", "an", "object"], REASON_NOT_OBJECT)

    def test_missing_fields_are_rejected_with_stable_reason(self) -> None:
        for field in valid_payload("FactCheck"):
            with self.subTest(field=field):
                payload = valid_payload("FactCheck")
                del payload[field]
                self.assert_invalid(payload, REASON_MISSING_FIELD, field)

    def test_additional_fields_are_rejected_with_stable_reason(self) -> None:
        for extra_field in ("evidenceId", "unexpectedField"):
            with self.subTest(field=extra_field):
                payload = valid_payload("FactCheck")
                payload[extra_field] = "synthetic"
                self.assert_invalid(payload, REASON_ADDITIONAL_FIELD, extra_field)

    def test_wrong_types_are_rejected_with_stable_reason(self) -> None:
        cases = (
            ("sourceType", 123),
            ("title", None),
            ("url", 123),
            ("text", ["synthetic"]),
            ("category", None),
            ("sourceName", False),
            ("license", 42),
            ("datasetVersion", 1),
            ("ingestedAt", 20261226),
        )
        for field, value in cases:
            with self.subTest(field=field):
                payload = valid_payload("FactCheck")
                payload[field] = value
                self.assert_invalid(payload, REASON_INVALID_TYPE, field)

    def test_unknown_source_type_is_rejected(self) -> None:
        payload = valid_payload("FactCheck")
        payload["sourceType"] = "UnknownSource"
        self.assert_invalid(payload, REASON_INVALID_ENUM, "sourceType")

    def test_unknown_category_is_rejected_without_expanding_enum(self) -> None:
        for category in ("Unknown", "Unsure"):
            with self.subTest(category=category):
                payload = valid_payload("FactCheck")
                payload["category"] = category
                self.assert_invalid(payload, REASON_INVALID_ENUM, "category")

    def test_url_must_be_null_for_model_analysis_and_user_reports(self) -> None:
        for source_type in ("ModelAnalysis", "UserReports"):
            with self.subTest(sourceType=source_type):
                payload = valid_payload(source_type)
                payload["url"] = "https://example.org/must-not-be-present"
                self.assert_invalid(payload, REASON_URL_NOT_NULL, "url")


def run_validation_benchmark(
    iterations: int = 2000,
    *,
    rounds: int = 5,
    warmup_iterations: int = 200,
) -> dict:
    """Measure validation latency without inventing a performance target.

    Methodology: warm up with valid, early-invalid (unknown category), and
    late-invalid (private-IP URL reaching semantic URL validation)
    payloads; then measure each category separately over multiple rounds.
    Reported latencies are per-validation seconds (median and mean across
    rounds). No network or DNS is involved.
    """

    if iterations < 1 or rounds < 1 or warmup_iterations < 0:
        raise ValueError("iterations/rounds must be positive and warmup non-negative")

    valid = valid_payload("FactCheck")
    early_invalid = valid_payload("FactCheck")
    early_invalid["category"] = "Unsure"
    late_invalid = valid_payload("FactCheck")
    late_invalid["url"] = "http://127.0.0.1/a"

    def count_outcomes(payload, expect_valid: bool, count: int) -> int:
        successes = 0
        rejections = 0
        for _ in range(count):
            try:
                validate_payload(payload)
                successes += 1
            except PayloadValidationError:
                rejections += 1
        return successes if expect_valid else rejections

    for _ in range(warmup_iterations):
        count_outcomes(valid, True, 1)
        count_outcomes(early_invalid, False, 1)
        count_outcomes(late_invalid, False, 1)

    def measure(payload, expect_valid: bool) -> dict:
        durations: list[float] = []
        successes = 0
        rejections = 0
        for _ in range(rounds):
            started = time.perf_counter()
            successes_round = 0
            rejections_round = 0
            for _ in range(iterations):
                try:
                    validate_payload(payload)
                    successes_round += 1
                except PayloadValidationError:
                    rejections_round += 1
            durations.append((time.perf_counter() - started) / iterations)
            successes += successes_round
            rejections += rejections_round
        return {
            "iterations_per_round": iterations,
            "rounds": rounds,
            "validations": iterations * rounds,
            "accepted": successes,
            "rejected": rejections,
            "median_seconds_per_validation": statistics.median(durations),
            "average_seconds_per_validation": sum(durations) / len(durations),
        }

    return {
        "methodology": (
            "warmup, then separate multi-round timing of valid, "
            "early-invalid (unknown category), and late-invalid "
            "(private-IP URL) FactCheck payloads; deterministic synthetic "
            "fixtures; no network or DNS"
        ),
        "warmup_iterations": warmup_iterations,
        "valid": measure(valid, True),
        "early_invalid": measure(early_invalid, False),
        "late_invalid": measure(late_invalid, False),
    }


class TitleAndFormatTests(unittest.TestCase):
    def assert_invalid(self, payload, reason: str, field: str | None = None) -> None:
        with self.assertRaises(PayloadValidationError) as caught:
            validate_payload(payload)
        self.assertEqual(caught.exception.reason, reason)
        self.assertEqual(caught.exception.field, field)

    def test_title_empty_and_whitespace_only_rejected(self) -> None:
        for value in ("", "   ", "\t\n\r", "\u00a0", "\u2028", " \u2003 "):
            with self.subTest(invalid=repr(value)):
                payload = valid_payload("FactCheck")
                payload["title"] = value
                self.assert_invalid(payload, REASON_INVALID_FORMAT, "title")

        payload = valid_payload("FactCheck")
        payload["title"] = "  padded title  "
        self.assertEqual(validate_payload(payload)["title"], "  padded title  ")

    def test_trailing_newline_rejected_in_version_and_timestamp(self) -> None:
        payload = valid_payload("FactCheck")
        payload["datasetVersion"] = "a\n"
        self.assert_invalid(payload, REASON_INVALID_FORMAT, "datasetVersion")

        payload = valid_payload("FactCheck")
        payload["ingestedAt"] = "2026-12-26T00:00:00Z\n"
        self.assert_invalid(payload, REASON_INVALID_FORMAT, "ingestedAt")

    def test_title_length_boundary_300_passes_301_fails(self) -> None:
        payload = valid_payload("FactCheck")
        payload["title"] = "a" * 300
        self.assertEqual(validate_payload(payload)["title"], "a" * 300)

        payload["title"] = "a" * 301
        self.assert_invalid(payload, REASON_TOO_LONG, "title")

    def test_user_reports_title_must_match_exactly(self) -> None:
        payload = valid_payload("UserReports")
        self.assertEqual(
            validate_payload(payload)["title"],
            "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها",
        )

        payload["title"] = "Generic report title fixture"
        self.assert_invalid(payload, REASON_INVALID_FORMAT, "title")

    def test_dataset_version_length_and_character_boundaries(self) -> None:
        for value in ("a", "A" * 64, "dataset-v1.0_egy", "0123._-"):
            with self.subTest(valid=value):
                payload = valid_payload("FactCheck")
                payload["datasetVersion"] = value
                self.assertEqual(validate_payload(payload)["datasetVersion"], value)

        for value in ("", "a" * 65, "a/b", "a b", "a@b", "a:b", "a+b", "abc\n", "بيانات", "a😀"):
            with self.subTest(invalid=value):
                payload = valid_payload("FactCheck")
                payload["datasetVersion"] = value
                self.assert_invalid(payload, REASON_INVALID_FORMAT, "datasetVersion")

    def test_ingested_at_format_and_calendar_validity(self) -> None:
        payload = valid_payload("FactCheck")
        payload["ingestedAt"] = "2024-02-29T23:59:59Z"
        self.assertEqual(validate_payload(payload)["ingestedAt"], "2024-02-29T23:59:59Z")

        invalid_values = (
            "2026-13-01T00:00:00Z",
            "2026-02-30T00:00:00Z",
            "2026-01-01T24:00:00Z",
            "2026-01-01T00:60:00Z",
            "2026-01-01T00:00:60Z",
            "2026-01-01T00:00:00.123Z",
            "2026-01-01T00:00:00+00:00",
            "2026-01-01T00:00:00z",
            "2026-01-01 00:00:00Z",
        )
        for value in invalid_values:
            with self.subTest(invalid=value):
                payload = valid_payload("FactCheck")
                payload["ingestedAt"] = value
                self.assert_invalid(payload, REASON_INVALID_FORMAT, "ingestedAt")


class UrlPolicyTests(unittest.TestCase):
    def assert_invalid_url(self, source_type: str, url, reason: str = REASON_INVALID_URL) -> None:
        payload = valid_payload(source_type)
        payload["url"] = url
        with self.assertRaises(PayloadValidationError) as caught:
            validate_payload(payload)
        self.assertEqual(caught.exception.reason, reason)
        self.assertEqual(caught.exception.field, "url")

    def test_threat_feed_valid_public_urls_pass(self) -> None:
        for url in (
            "https://example.org/threat-source?x=1#fragment",
            "http://sub.example.org:8080/a",
            "https://8.8.8.8/path",
            "https://example.org:1/a",
            "https://example.org:65535/a",
            "https://[2606:4700:4700::1111]/path",
            "https://[::ffff:8.8.8.8]/path",
        ):
            with self.subTest(url=url):
                payload = valid_payload("ThreatFeed")
                payload["url"] = url
                self.assertEqual(validate_payload(payload)["url"], url)

    def test_threat_feed_invalid_urls_fail(self) -> None:
        for url in (
            None,
            "",
            "ftp://example.org/a",
            "/relative/path",
            "//example.org/path",
            "https://user@example.org/a",
            "https://user:pass@example.org/a",
            "http://localhost/a",
            "http://sub.localhost/a",
            "http://127.0.0.1/a",
            "http://10.0.0.1/a",
            "http://192.168.1.1/a",
            "http://169.254.1.1/a",
            "http://100.64.0.1/a",
            "http://[::1]/a",
            "http://[fe80::1]/a",
            "http://[::ffff:127.0.0.1]/a",
            "https://example/a",
            "https://example.org:99999/a",
            "https://exam ple.org/a",
            "https://example.org:0/a",
            "https://example.org:65536/a",
            "https://example.org:abc/a",
            "https://example.org/a\\b",
            "https://example.org\\@127.0.0.1/a",
            "https://example.org./a",
            "https://münchen.de/a",
            "https://my_host.example.org/a",
        ):
            with self.subTest(url=url):
                self.assert_invalid_url("ThreatFeed", url)

    def test_fact_check_and_knowledge_base_nullable_public_urls(self) -> None:
        for source_type in ("FactCheck", "KnowledgeBase"):
            with self.subTest(sourceType=source_type, case="null"):
                payload = valid_payload(source_type)
                payload["url"] = None
                self.assertIsNone(validate_payload(payload)["url"])
            with self.subTest(sourceType=source_type, case="public"):
                payload = valid_payload(source_type)
                payload["url"] = "https://example.org/source"
                self.assertEqual(validate_payload(payload)["url"], "https://example.org/source")
            with self.subTest(sourceType=source_type, case="private"):
                self.assert_invalid_url(source_type, "http://127.0.0.1/a")
            with self.subTest(sourceType=source_type, case="userinfo"):
                self.assert_invalid_url(source_type, "https://user@example.org/a")

    def test_url_unicode_whitespace_rejected(self) -> None:
        for whitespace in (" ", "\t", "\n", "\r", "\u00a0", "\u2028", "\u2029", "\u2003", "\u3000"):
            with self.subTest(whitespace=repr(whitespace)):
                self.assert_invalid_url(
                    "FactCheck",
                    f"https://example.org/a{whitespace}b",
                )

    def test_url_userinfo_and_ftp_rejected(self) -> None:
        for source_type in ("FactCheck", "KnowledgeBase", "ThreatFeed"):
            for url in (
                "ftp://example.org/a",
                "FTP://example.org/a",
                "FtP://example.org/a",
                "https://user@example.org/a",
                "https://user:pass@example.org/a",
                "https://example.org/path@segment",
            ):
                with self.subTest(sourceType=source_type, url=url):
                    if url.endswith("path@segment"):
                        payload = valid_payload(source_type)
                        payload["url"] = url
                        self.assertEqual(validate_payload(payload)["url"], url)
                    else:
                        self.assert_invalid_url(source_type, url)

    def test_empty_url_rejected_for_fact_check_and_knowledge_base(self) -> None:
        for source_type in ("FactCheck", "KnowledgeBase"):
            with self.subTest(sourceType=source_type):
                self.assert_invalid_url(source_type, "")

    def test_url_non_http_schemes_and_schemeless_rejected(self) -> None:
        for source_type in ("FactCheck", "KnowledgeBase", "ThreatFeed"):
            for url in (
                "javascript:alert(1)",
                "file:///etc/passwd",
                "example.com/path",
            ):
                with self.subTest(sourceType=source_type, url=url):
                    self.assert_invalid_url(source_type, url)

    def test_url_http_https_and_null_accepted(self) -> None:
        for url in ("http://example.org/a", "https://example.org/a", "HTTP://example.org/a"):
            with self.subTest(url=url):
                payload = valid_payload("FactCheck")
                payload["url"] = url
                self.assertEqual(validate_payload(payload)["url"], url)

        payload = valid_payload("FactCheck")
        payload["url"] = None
        self.assertIsNone(validate_payload(payload)["url"])

    def test_url_length_boundary(self) -> None:
        payload = valid_payload("ThreatFeed")
        payload["url"] = "https://example.org/" + "a" * 2028
        self.assertEqual(len(payload["url"]), 2048)
        self.assertEqual(validate_payload(payload), payload)

        payload["url"] = "https://example.org/" + "a" * 2029
        with self.assertRaises(PayloadValidationError) as caught:
            validate_payload(payload)
        self.assertEqual(caught.exception.reason, REASON_TOO_LONG)
        self.assertEqual(caught.exception.field, "url")


class SchemaLoadingTests(unittest.TestCase):
    def test_default_schema_path_is_module_relative_and_loads(self) -> None:
        self.assertEqual(default_schema_path(), PAYLOAD_MODULE.parent.parent / "contracts" / "qdrant" / "payload-schema.json")
        schema = load_payload_schema()
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")

    def test_missing_schema_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing-schema.json"
            with self.assertRaises(PayloadSchemaError) as caught:
                load_payload_schema(missing)
        self.assertEqual(caught.exception.reason, REASON_SCHEMA_UNREADABLE)

    def test_malformed_schema_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "schema.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(PayloadSchemaError) as caught:
                load_payload_schema(path)
        self.assertEqual(caught.exception.reason, REASON_SCHEMA_INVALID)

    def test_unsupported_schema_dialect_fails_closed(self) -> None:
        schema = load_payload_schema()
        schema["$schema"] = "https://example.org/unsupported-dialect"
        with self.assertRaises(PayloadSchemaError) as caught:
            validate_payload(valid_payload("FactCheck"), schema=schema)
        self.assertEqual(caught.exception.reason, REASON_SCHEMA_INVALID)

    def test_schema_shape_deviation_fails_closed(self) -> None:
        schema = copy.deepcopy(load_payload_schema())
        schema["additionalProperties"] = True
        with self.assertRaises(PayloadSchemaError) as caught:
            validate_payload(valid_payload("FactCheck"), schema=schema)
        self.assertEqual(caught.exception.reason, REASON_SCHEMA_INVALID)

    def test_non_serializable_schema_values_fail_closed(self) -> None:
        cases = (
            ("object", object()),
            ("nan", float("nan")),
        )
        for label, value in cases:
            with self.subTest(case=label):
                schema = copy.deepcopy(load_payload_schema())
                schema["extra"] = value
                with self.assertRaises(PayloadSchemaError) as caught:
                    validate_payload(valid_payload("FactCheck"), schema=schema)
                self.assertEqual(caught.exception.reason, REASON_SCHEMA_INVALID)


class BoundaryTests(unittest.TestCase):
    def test_validator_module_has_no_network_or_qdrant_client_imports(self) -> None:
        source = PAYLOAD_MODULE.read_text(encoding="utf-8")
        for forbidden in (
            "import qdrant",
            "from qdrant",
            "import urllib",
            "import requests",
            "import socket",
            "import http.client",
            "urlopen",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)

    def test_reason_codes_are_stable_strings(self) -> None:
        self.assertEqual(REASON_NOT_OBJECT, "NOT_OBJECT")
        self.assertEqual(REASON_MISSING_FIELD, "MISSING_FIELD")
        self.assertEqual(REASON_ADDITIONAL_FIELD, "ADDITIONAL_FIELD")
        self.assertEqual(REASON_INVALID_TYPE, "INVALID_TYPE")
        self.assertEqual(REASON_INVALID_ENUM, "INVALID_ENUM")
        self.assertEqual(REASON_URL_NOT_NULL, "URL_NOT_NULL")
        self.assertEqual(REASON_SCHEMA_UNREADABLE, "SCHEMA_UNREADABLE")
        self.assertEqual(REASON_SCHEMA_INVALID, "SCHEMA_INVALID")
        self.assertEqual(REASON_TOO_LONG, "TOO_LONG")
        self.assertEqual(REASON_INVALID_FORMAT, "INVALID_FORMAT")
        self.assertEqual(REASON_INVALID_URL, "INVALID_URL")

    def test_validation_benchmark_smoke(self) -> None:
        result = run_validation_benchmark(iterations=25, rounds=2, warmup_iterations=5)
        self.assertEqual(result["warmup_iterations"], 5)
        for category in ("valid", "early_invalid", "late_invalid"):
            with self.subTest(category=category):
                measurements = result[category]
                self.assertEqual(measurements["iterations_per_round"], 25)
                self.assertEqual(measurements["rounds"], 2)
                self.assertEqual(measurements["validations"], 50)
                self.assertGreaterEqual(measurements["median_seconds_per_validation"], 0.0)
                self.assertGreaterEqual(measurements["average_seconds_per_validation"], 0.0)
        self.assertEqual(result["valid"]["accepted"], 50)
        self.assertEqual(result["early_invalid"]["rejected"], 50)
        self.assertEqual(result["late_invalid"]["rejected"], 50)


if __name__ == "__main__":
    unittest.main()
