"""Verify logger configuration in isolated child processes."""

import json
import subprocess
import sys
import unittest

from rasid_ai.logging_config import build_logging_config


class LoggingConfigTests(unittest.TestCase):
    def test_access_logging_is_discarded(self):
        config = build_logging_config("test-version")
        access = config["loggers"]["uvicorn.access"]
        self.assertEqual(access["handlers"], ["discard"])
        self.assertFalse(access["propagate"])
        self.assertEqual(
            config["handlers"]["discard"]["class"], "logging.NullHandler"
        )

    def test_server_and_client_logs_exclude_raw_content(self):
        script = """
import logging
from uuid import UUID
from rasid_ai.logging_config import configure_logging

configure_logging("test-version")
logging.getLogger("rasid-ai.requests").info(
    "fictional-request-content-sentinel",
    extra={
        "trace_id": UUID("00000000-0000-4000-8000-000000000001"),
        "endpoint": "/v1/health",
        "latency_ms": 1,
    },
)
logging.getLogger("uvicorn.access").info(
    "GET /fictional-access-sentinel?key=fictional-query-sentinel"
)
try:
    raise RuntimeError("fictional-exception-sentinel")
except RuntimeError:
    logging.getLogger("uvicorn.error").exception(
        "fictional-server-message-sentinel"
    )
logging.getLogger("httpx").warning(
    "fictional-http-client-sentinel"
)
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", script],
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(result.stderr, "")
        self.assertNotIn("sentinel", result.stdout)
        records = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(records), 3)
        self.assertEqual(
            records[0]["traceId"],
            "00000000-0000-4000-8000-000000000001",
        )
        for record in records:
            self.assertEqual(record["service"], "rasid-ai")
            self.assertEqual(record["version"], "test-version")
            self.assertNotIn("message", record)

    def test_root_logger_also_uses_metadata_formatting(self):
        script = """
import logging
from rasid_ai.logging_config import configure_logging
configure_logging("test-version")
logging.warning("fictional-root-secret-sentinel")
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", script],
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertNotIn("sentinel", result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["level"], "WARNING")


if __name__ == "__main__":
    unittest.main(verbosity=2)
