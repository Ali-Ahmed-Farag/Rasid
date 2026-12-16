"""Keep proposed aggregate operational counters without request content."""

import math
from threading import Lock

from rasid_ai.logging_policy import ENDPOINTS


class RequestCounters:
    """Count requests and accumulated latency for established route templates.

    State is process-local and resets on restart.
    No request IDs, content, individual results or latency samples are retained.
    These aggregates do not provide percentile measurements.
    """

    def __init__(self):
        self._lock = Lock()
        self._values = {
            endpoint: {"request_count": 0, "latency_ms_total": 0.0}
            for endpoint in sorted(ENDPOINTS)
        }

    def record(self, endpoint: str | None, latency_ms: float) -> None:
        if not isinstance(endpoint, str) or endpoint not in ENDPOINTS:
            return
        if (
            type(latency_ms) not in (int, float)
            or not math.isfinite(latency_ms)
            or latency_ms < 0
        ):
            return
        with self._lock:
            values = self._values[endpoint]
            values["request_count"] += 1
            values["latency_ms_total"] += latency_ms

    def snapshot(self) -> dict:
        with self._lock:
            return {
                endpoint: dict(values)
                for endpoint, values in self._values.items()
            }
