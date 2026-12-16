"""Verify exclusion of untrusted content from request log formatting."""

import json
import logging
import unittest
from uuid import UUID

from rasid_ai.logging_policy import RequestMetadataFormatter


class LoggingPolicyTests(unittest.TestCase):
    def setUp(self):
        self.formatter = RequestMetadataFormatter(version="test-version")

    def record(self):
        return logging.LogRecord(
            name="rasid-ai",
            level=logging.INFO,
            pathname="/fictional/path",
            lineno=1,
            msg="fictional-message-sentinel %s",
            args=("fictional-key-sentinel",),
            exc_info=None,
        )

    def test_allowed_operational_fields(self):
        record = self.record()
        record.trace_id = UUID("00000000-0000-4000-8000-000000000001")
        record.endpoint = "/v1/health"
        record.latency_ms = 1.25
        payload = json.loads(self.formatter.format(record))
        self.assertEqual(set(payload), {
            "timestamp", "level", "service", "version",
            "traceId", "endpoint", "latencyMs",
        })
        self.assertEqual(payload["traceId"], str(record.trace_id))
        self.assertEqual(payload["endpoint"], "/v1/health")
        self.assertEqual(payload["latencyMs"], 1.25)

    def test_message_arguments_and_extra_content_are_excluded(self):
        record = self.record()
        forbidden = {
            "content": "fictional-body-sentinel",
            "ocrText": "fictional-ocr-sentinel",
            "api_key": "fictional-api-key-sentinel",
            "url": "https://example.org/?secret=fictional-query-sentinel",
            "phone": "fictional-phone-sentinel",
            "verdict": "fictional-verdict-sentinel",
            "category": "fictional-category-sentinel",
        }
        for name, value in forbidden.items():
            setattr(record, name, value)

        output = self.formatter.format(record)
        self.assertNotIn("fictional-message-sentinel", output)
        self.assertNotIn("fictional-key-sentinel", output)
        for value in forbidden.values():
            self.assertNotIn(value, output)

    def test_exception_and_stack_content_are_excluded(self):
        record = self.record()
        try:
            raise RuntimeError("fictional-exception-sentinel")
        except RuntimeError as error:
            record.exc_info = (type(error), error, error.__traceback__)
        record.stack_info = "fictional-stack-sentinel"
        output = self.formatter.format(record)
        self.assertNotIn("fictional-exception-sentinel", output)
        self.assertNotIn("fictional-stack-sentinel", output)

    def test_raw_path_and_unvalidated_trace_are_excluded(self):
        record = self.record()
        record.endpoint = "/private/fictional-content-sentinel"
        record.trace_id = "fictional-invalid-trace-sentinel"
        payload = json.loads(self.formatter.format(record))
        self.assertNotIn("endpoint", payload)
        self.assertNotIn("traceId", payload)

    def test_invalid_latency_is_excluded(self):
        for latency in (-1, float("nan"), float("inf"), True, "secret"):
            with self.subTest(value=latency):
                record = self.record()
                record.latency_ms = latency
                payload = json.loads(self.formatter.format(record))
                self.assertNotIn("latencyMs", payload)


if __name__ == "__main__":
    unittest.main(verbosity=2)
