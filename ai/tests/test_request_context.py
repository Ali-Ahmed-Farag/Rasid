"""Test typed request context and safe error correlation metadata."""

import asyncio
import json
import logging
import unittest
from uuid import UUID, uuid4

from rasid_ai.logging_policy import RequestMetadataFormatter
from rasid_ai.request_context import REQUEST_TRACE_ID, resolve_request_id


class RequestContextTests(unittest.TestCase):
    def record(self):
        return logging.LogRecord(
            "review-test", logging.ERROR, "", 0,
            "fictional-private-message-sentinel", (), None,
        )

    def formatted(self, record):
        return json.loads(RequestMetadataFormatter("test-version").format(record))

    def test_context_supplies_trace_and_resets(self):
        trace_id = uuid4()
        token = REQUEST_TRACE_ID.set(trace_id)
        try:
            self.assertEqual(
                self.formatted(self.record())["traceId"], str(trace_id)
            )
        finally:
            REQUEST_TRACE_ID.reset(token)
        self.assertNotIn("traceId", self.formatted(self.record()))

    def test_exception_metadata_survives_context_exit(self):
        trace_id = uuid4()
        error = RuntimeError("fictional-exception-sentinel")
        error._rasid_trace_id = trace_id
        error._rasid_error_code = "internal_error"
        record = self.record()
        record.exc_info = (type(error), error, None)
        payload = self.formatted(record)
        self.assertEqual(payload["traceId"], str(trace_id))
        self.assertEqual(payload["errorCode"], "internal_error")
        self.assertNotIn("sentinel", json.dumps(payload))

    def test_only_established_error_codes_are_emitted(self):
        record = self.record()
        record.error_code = "fictional-private-code-sentinel"
        self.assertNotIn("errorCode", self.formatted(record))
        record.error_code = "validation_error"
        self.assertEqual(
            self.formatted(record)["errorCode"], "validation_error"
        )

    def test_valid_and_absent_ids(self):
        trace_id = uuid4()
        self.assertEqual(resolve_request_id(str(trace_id)), trace_id)
        first = resolve_request_id(None)
        second = resolve_request_id(None)
        self.assertIsInstance(first, UUID)
        self.assertEqual(first.version, 4)
        self.assertNotEqual(first, second)

    def test_invalid_id_does_not_echo_supplied_value(self):
        for value in ("", " ", "fictional-invalid-id-sentinel", 123):
            with self.subTest(value=value):
                with self.assertRaises(ValueError) as captured:
                    resolve_request_id(value)
                self.assertEqual(str(captured.exception), "Invalid request ID.")

    def test_async_context_isolation(self):
        trace_ids = [uuid4() for _ in range(12)]

        async def observe(trace_id):
            token = REQUEST_TRACE_ID.set(trace_id)
            try:
                await asyncio.sleep(0)
                return self.formatted(self.record())["traceId"]
            finally:
                REQUEST_TRACE_ID.reset(token)

        async def run():
            return await asyncio.gather(*(observe(value) for value in trace_ids))

        self.assertEqual(
            asyncio.run(run()),
            [str(value) for value in trace_ids],
        )
        self.assertIsNone(REQUEST_TRACE_ID.get())


if __name__ == "__main__":
    unittest.main(verbosity=2)
