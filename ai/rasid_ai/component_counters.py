"""Maintain content-free aggregate component metrics."""

import math
from threading import Lock

from rasid_ai.orchestrator import AGENT_ORDER


class ComponentCounters:
    """Keep process-local agent and provider aggregates."""

    def __init__(self):
        self._lock = Lock()

        self._agents = {
            name: {
                "Succeeded": 0,
                "Failed": 0,
                "Skipped": 0,
                "latency_ms_total": 0.0,
            }
            for name in AGENT_ORDER
        }

        self._provider = {
            "attempts": 0,
            "succeeded": 0,
            "failed": 0,
            "latency_ms_total": 0.0,
        }

    @staticmethod
    def _valid_latency(value):
        return (
            type(value) in (int, float)
            and math.isfinite(value)
            and value >= 0
        )

    def record_agent(self, name, status, latency_ms):
        if (
            type(name) is not str
            or name not in self._agents
            or type(status) is not str
            or status not in ("Succeeded", "Failed", "Skipped")
            or not self._valid_latency(latency_ms)
        ):
            return

        with self._lock:
            values = self._agents[name]
            values[status] += 1
            values["latency_ms_total"] += latency_ms

    def record_provider(self, succeeded, latency_ms):
        if (
            type(succeeded) is not bool
            or not self._valid_latency(latency_ms)
        ):
            return

        with self._lock:
            self._provider["attempts"] += 1

            key = "succeeded" if succeeded else "failed"
            self._provider[key] += 1

            self._provider["latency_ms_total"] += latency_ms

    def snapshot(self):
        with self._lock:
            return {
                "agents": {
                    name: dict(values)
                    for name, values in self._agents.items()
                },
                "provider": dict(self._provider),
            }
