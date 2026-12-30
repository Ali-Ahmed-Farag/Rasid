"""Test the shared PII boundary with the delivered DE implementation."""

import io
import json
import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rasid_ai.errors import ServiceError
from rasid_ai.logging_policy import RequestMetadataFormatter
from rasid_ai.shared_pii import (
    SharedPii,
    SharedPiiLoadError,
    initialize_shared_pii,
)


CONTRACTS = Path("/de/contracts/pii")


class SharedPiiTests(unittest.TestCase):

    def setUp(self):
        self.output = io.StringIO()
        self.logger = logging.Logger("shared-pii-test")
        handler = logging.StreamHandler(self.output)
        handler.setFormatter(RequestMetadataFormatter("test-version"))
        self.logger.addHandler(handler)

    def test_all_shared_cases(self):
        instance = SharedPii(CONTRACTS / "patterns.json")
        cases = json.loads(
            (CONTRACTS / "cases.json").read_text(encoding="utf-8")
        )

        self.assertEqual(instance.version, "1.3.0")
        self.assertTrue(cases)

        for case in cases:
            with self.subTest(case=case["id"]):
                expected_failure = case.get("expectFailure", False)

                self.assertIs(type(expected_failure), bool)

                if expected_failure:
                    with self.assertRaises(ServiceError) as caught:
                        instance.scrub(case["input"])

                    self.assertEqual(
                        caught.exception.code,
                        "pii_scrub_failed",
                    )
                else:
                    self.assertTrue(
                        instance.scrub(case["input"]) == case["expected"],
                        "Shared PII output mismatch",
                    )

    def test_multilingual_scrubbing(self):
        instance = SharedPii(CONTRACTS / "patterns.json")

        samples = [
            "Contact synthetic@example.com",
            "تواصل عبر synthetic@example.com",
            "تواصل Contact synthetic@example.com",
        ]

        for sample in samples:
            result = instance.scrub(sample)
            self.assertNotIn("synthetic@example.com", result)
            self.assertIn("[EMAIL]", result)

    def test_successful_initialization_logs_version(self):
        instance = initialize_shared_pii(
            CONTRACTS / "patterns.json",
            logger=self.logger,
        )

        record = json.loads(self.output.getvalue())

        self.assertEqual(instance.version, "1.3.0")
        self.assertEqual(record["patternsVersion"], "1.3.0")
        self.assertNotIn("regex", record)

    def test_missing_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-sentinel.json"

            with self.assertRaises(SharedPiiLoadError):
                initialize_shared_pii(path, logger=self.logger)

        record = json.loads(self.output.getvalue())
        self.assertEqual(record["errorCode"], "pii_scrub_failed")
        self.assertNotIn("patternsVersion", record)
        self.assertNotIn("private-sentinel", self.output.getvalue())

    def test_invalid_json_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "patterns.json"
            path.write_text("private-invalid-json", encoding="utf-8")

            with self.assertRaises(SharedPiiLoadError):
                initialize_shared_pii(path, logger=self.logger)

        self.assertNotIn("private-invalid-json", self.output.getvalue())

    def test_version_drift_fails_closed(self):
        data = json.loads(
            (CONTRACTS / "patterns.json").read_text(encoding="utf-8")
        )
        data["version"] = "0.0.0"

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "patterns.json"
            path.write_text(json.dumps(data), encoding="utf-8")

            with self.assertRaises(SharedPiiLoadError):
                initialize_shared_pii(path, logger=self.logger)

        self.assertNotIn("patternsVersion", self.output.getvalue())

    def test_missing_library_fails_closed(self):
        with patch.dict("sys.modules", {"pii": None}):
            with self.assertRaises(SharedPiiLoadError):
                SharedPii(CONTRACTS / "patterns.json")

    def test_scrubber_failure_is_sanitized(self):
        instance = SharedPii(CONTRACTS / "patterns.json")

        with patch.object(
            instance,
            "_scrub",
            side_effect=RuntimeError("private-sentinel"),
        ):
            with self.assertRaises(ServiceError) as error:
                instance.scrub("private-content")

        self.assertEqual(error.exception.code, "pii_scrub_failed")
        self.assertNotIn("private-sentinel", str(error.exception))

    def test_unapproved_version_metadata_is_excluded(self):
        for value in ("private-sentinel", "0.0.0", None, 123):
            self.logger.info(
                "private-message",
                extra={"patterns_version": value},
            )

        for line in self.output.getvalue().splitlines():
            self.assertNotIn("patternsVersion", json.loads(line))

        self.assertNotIn("private-sentinel", self.output.getvalue())
        self.assertNotIn("private-message", self.output.getvalue())


    def test_runtime_initializes_validated_shared_pii(self):
        import os
        from contextlib import redirect_stdout
        from rasid_ai.runtime import create_offline_runtime_app

        for mode in (
            "offline-integration",
            "offline-bilingual-draft",
        ):
            with self.subTest(mode=mode):
                output = io.StringIO()

                with patch.dict(os.environ, {
                    "RASID_AI_RUNTIME_MODE": mode,
                    "RASID_AI_SERVICE_KEY": "synthetic-test-key",
                    "RASID_PII_PATTERNS_PATH": str(
                        CONTRACTS / "patterns.json"
                    ),
                }):
                    with redirect_stdout(output):
                        app = create_offline_runtime_app()

                self.assertEqual(
                    app.state.shared_pii.version,
                    "1.3.0",
                )

                record = json.loads(output.getvalue())
                self.assertEqual(
                    record["patternsVersion"],
                    "1.3.0",
                )

                for sample in (
                    "Contact synthetic@example.com",
                    "تواصل عبر synthetic@example.com",
                    "تواصل Contact synthetic@example.com",
                ):
                    result = app.state.shared_pii.scrub(sample)
                    self.assertIn("[EMAIL]", result)
                    self.assertNotIn(
                        "synthetic@example.com",
                        result,
                    )


    def test_bd95_email_redaction_preserves_original_offsets(self):
        from rasid_ai.unicode_privacy import BLOCKED_MARKS

        instance = SharedPii(CONTRACTS / "patterns.json")
        self.assertEqual(len(BLOCKED_MARKS), 22)

        email = "synthetic@example.com"

        for prefix in ("Contact ", "تواصل عبر ", "Rasid تواصل "):
            for mark in BLOCKED_MARKS:
                for position in range(1, len(email)):
                    affected = (
                        email[:position] + mark + email[position:]
                    )

                    with self.subTest(
                        codepoint=hex(ord(mark)),
                        position=position,
                    ):
                        self.assertEqual(
                            instance.scrub(prefix + affected),
                            prefix + "[EMAIL]",
                        )

                self.assertEqual(
                    instance.scrub(prefix + mark + email + mark),
                    prefix + mark + "[EMAIL]" + mark,
                )

    def test_bd95_preserves_marked_non_pii_text(self):
        from rasid_ai.unicode_privacy import BLOCKED_MARKS

        instance = SharedPii(CONTRACTS / "patterns.json")

        for sample in (
            "Ordinary message",
            "رسالة عادية",
            "Rasid رسالة عادية",
        ):
            for mark in BLOCKED_MARKS:
                for position in range(len(sample) + 1):
                    affected = (
                        sample[:position] + mark + sample[position:]
                    )

                    self.assertEqual(
                        instance.scrub(affected),
                        affected,
                    )
