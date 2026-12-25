"""Verify bounded, content-free component counters."""

import unittest
from concurrent.futures import ThreadPoolExecutor

from rasid_ai.component_counters import ComponentCounters


class ComponentCountersTests(unittest.TestCase):

    def setUp(self):
        self.counters = ComponentCounters()

    def test_agent_outcomes(self):
        for status in ("Succeeded", "Failed", "Skipped"):
            self.counters.record_agent(
                "messageAnalyzer", status, 2.0
            )

        values = self.counters.snapshot()["agents"]["messageAnalyzer"]

        self.assertEqual(values["Succeeded"], 1)
        self.assertEqual(values["Failed"], 1)
        self.assertEqual(values["Skipped"], 1)
        self.assertEqual(values["latency_ms_total"], 6.0)

    def test_provider_attempts(self):
        self.counters.record_provider(True, 5.0)
        self.counters.record_provider(False, 3.0)

        values = self.counters.snapshot()["provider"]

        self.assertEqual(values["attempts"], 2)
        self.assertEqual(values["succeeded"], 1)
        self.assertEqual(values["failed"], 1)
        self.assertEqual(values["latency_ms_total"], 8.0)

    def test_private_labels_are_excluded(self):
        samples = (
            "private English content",
            "محتوى عربي خاص",
            "رسالة Mixed خاصة",
        )

        for sample in samples:
            self.counters.record_agent(sample, "Succeeded", 1)
            self.counters.record_agent("messageAnalyzer", sample, 1)
            self.counters.record_provider(sample, 1)

        snapshot = repr(self.counters.snapshot())

        for sample in samples:
            self.assertNotIn(sample, snapshot)

        self.assertEqual(
            self.counters.snapshot()["provider"]["attempts"], 0
        )

    def test_invalid_latency_is_excluded(self):
        for value in (-1, float("inf"), float("nan"), True, "private"):
            self.counters.record_agent(
                "messageAnalyzer", "Succeeded", value
            )
            self.counters.record_provider(True, value)

        snapshot = self.counters.snapshot()

        self.assertEqual(
            snapshot["agents"]["messageAnalyzer"]["Succeeded"], 0
        )
        self.assertEqual(snapshot["provider"]["attempts"], 0)

    def test_snapshots_are_independent(self):
        snapshot = self.counters.snapshot()
        snapshot["provider"]["attempts"] = 100

        self.assertEqual(
            self.counters.snapshot()["provider"]["attempts"], 0
        )

    def test_instances_are_independent(self):
        other = ComponentCounters()
        self.counters.record_provider(True, 1)

        self.assertEqual(
            other.snapshot()["provider"]["attempts"], 0
        )

    def test_concurrent_updates(self):
        def record(_):
            self.counters.record_agent(
                "messageAnalyzer", "Succeeded", 1
            )
            self.counters.record_provider(True, 1)

        with ThreadPoolExecutor(max_workers=8) as executor:
            list(executor.map(record, range(500)))

        snapshot = self.counters.snapshot()

        self.assertEqual(
            snapshot["agents"]["messageAnalyzer"]["Succeeded"], 500
        )
        self.assertEqual(snapshot["provider"]["attempts"], 500)
        self.assertEqual(snapshot["provider"]["succeeded"], 500)
        self.assertEqual(snapshot["provider"]["latency_ms_total"], 500)
