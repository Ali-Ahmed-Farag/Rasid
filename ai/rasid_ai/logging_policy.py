"""Format allowlisted operational metadata without request content."""

import json
import logging
import math
from datetime import datetime, timezone
from uuid import UUID

from rasid_ai.errors import ERRORS
from rasid_ai.request_context import REQUEST_TRACE_ID

ENDPOINTS = frozenset({
    "/v1/health",
    "/v1/analyze/text",
    "/v1/analyze/link",
    "/v1/analyze/image",
})


class RequestMetadataFormatter(logging.Formatter):
    """Exclude messages, arguments, exception text and arbitrary extra fields.

    Version must come from trusted release metadata.
    Only typed correlation IDs and established error codes are retained.
    """

    def __init__(self, version: str):
        super().__init__()
        self.version = version

    def format(self, record: logging.LogRecord) -> str:
        metadata = {
            "timestamp": datetime.fromtimestamp(
                record.created, timezone.utc
            ).isoformat(),
            "level": record.levelname,
            "service": "rasid-ai",
            "version": self.version,
        }

        exception = (
            record.exc_info[1]
            if record.exc_info and len(record.exc_info) > 1
            else None
        )

        trace_candidates = (
            getattr(record, "trace_id", None),
            REQUEST_TRACE_ID.get(),
            getattr(exception, "_rasid_trace_id", None),
        )
        for trace_id in trace_candidates:
            if isinstance(trace_id, UUID):
                metadata["traceId"] = str(trace_id)
                break

        error_candidates = (
            getattr(record, "error_code", None),
            getattr(exception, "_rasid_error_code", None),
        )
        for code in error_candidates:
            if isinstance(code, str) and code in ERRORS:
                metadata["errorCode"] = code
                break

        endpoint = getattr(record, "endpoint", None)
        if isinstance(endpoint, str) and endpoint in ENDPOINTS:
            metadata["endpoint"] = endpoint

        latency = getattr(record, "latency_ms", None)
        if (
            type(latency) in (int, float)
            and math.isfinite(latency)
            and latency >= 0
        ):
            metadata["latencyMs"] = latency

        patterns_version = getattr(record, "patterns_version", None)
        if type(patterns_version) is str and patterns_version == "1.1.0":
            metadata["patternsVersion"] = patterns_version

        return json.dumps(metadata, ensure_ascii=True, allow_nan=False)
