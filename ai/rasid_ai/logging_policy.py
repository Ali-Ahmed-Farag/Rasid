"""Format allowlisted operational metadata without logging message content."""

import json
import logging
import math
from datetime import datetime, timezone
from uuid import UUID

ENDPOINTS = frozenset({
    "/v1/health",
    "/v1/analyze/text",
    "/v1/analyze/link",
    "/v1/analyze/image",
})


class RequestMetadataFormatter(logging.Formatter):
    """Ignore raw messages, arguments, exceptions and arbitrary extra fields.

    Version must come from trusted service release metadata.
    Other handlers and third-party loggers require separate configuration.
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

        trace_id = getattr(record, "trace_id", None)
        if isinstance(trace_id, UUID):
            metadata["traceId"] = str(trace_id)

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

        return json.dumps(metadata, ensure_ascii=True, allow_nan=False)
