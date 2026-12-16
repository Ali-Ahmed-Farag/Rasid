"""Test bounded-label aggregate counters and concurrent updates."""

import unittest
from concurrent.futures import ThreadPoolExecutor

from rasid_ai.operational_counters import RequestCounters


class OperationalCounterTests(unittest.TestCase):
    def test_count_latency_and_independent_snapshots(self):
        counters = RequestCounters()
        counters.record("/v1/health", 1.5)
        counters.record("/v1/health", 2.5)
        snapshot = counters.snapshot()
        self.assertEqual(snapshot["/v1/health"], {
            "request_count": 2,
            "latency_ms_total": 4.0,
        })
        snapshot["/v1/health"]["request_count"] = 999
        self.assertEqual(
            counters.snapshot()["/v1/health"]["request_count"], 2
        )

    def test_unknown_labels_and_invalid_latency_are_ignored(self):
        counters = RequestCounters()
        original = counters.snapshot()
        counters.record("/fictional-private-query-sentinel", 1)
        counters.record(None, 1)
        for latency in (-1, float("nan"), float("inf"), True, "secret"):
            counters.record("/v1/health", latency)
        self.assertEqual(counters.snapshot(), original)
        self.assertNotIn("sentinel", str(counters.snapshot()))

    def test_concurrent_updates_are_not_lost(self):
        counters = RequestCounters()
        with ThreadPoolExecutor(max_workers=4) as executor:
            list(executor.map(
                lambda _: counters.record("/v1/health", 1),
                range(1000),
            ))
        self.assertEqual(counters.snapshot()["/v1/health"], {
            "request_count": 1000,
            "latency_ms_total": 1000.0,
        })


if __name__ == "__main__":
    unittest.main(verbosity=2)
