"""Verify optional shared PII initialization in offline runtimes."""

import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from rasid_ai.runtime import create_offline_runtime_app
from rasid_ai.shared_pii import SharedPiiLoadError


class RuntimeSharedPiiTests(unittest.TestCase):

    def make_app(self, mode, path):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": mode,
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
            "RASID_PII_PATTERNS_PATH": path,
        }):
            return create_offline_runtime_app()

    def test_unconfigured_offline_runtime(self):
        for mode in (
            "offline-integration",
            "offline-bilingual-draft",
        ):
            with self.subTest(mode=mode):
                app = self.make_app(mode, "")
                self.assertIsNone(app.state.shared_pii)

    def test_invalid_configuration_rejects_startup(self):
        for mode in (
            "offline-integration",
            "offline-bilingual-draft",
        ):
            with self.subTest(mode=mode):
                output = io.StringIO()

                with redirect_stdout(output):
                    with self.assertRaises(SharedPiiLoadError):
                        self.make_app(
                            mode,
                            "/missing/private-sentinel.json",
                        )

                record = json.loads(output.getvalue())
                self.assertEqual(
                    record["errorCode"],
                    "pii_scrub_failed",
                )
                self.assertNotIn("patternsVersion", record)
                self.assertNotIn(
                    "private-sentinel",
                    output.getvalue(),
                )
