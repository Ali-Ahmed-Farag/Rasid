"""Verify content-free benchmark aggregation."""

import unittest
from dataclasses import replace

from rasid_ai.benchmark_metrics import (
    ScanMeasurement,
    nearest_rank,
    summarize_numbers,
    summarize_scans,
)


class BenchmarkMetricsTests(unittest.TestCase):

    def setUp(self):
        self.row = ScanMeasurement(
            route="text",
            mode="single",
            latency_seconds=0.5,
            outcome="success",
            contract_valid=True,
            input_tokens=100,
            output_tokens=20,
            charged_tokens=120,
            provider_calls=2,
        )

    def test_total_tokens(self):
        self.assertEqual(self.row.total_tokens, 120)

    def test_missing_usage_is_not_zero(self):
        row = replace(
            self.row,
            input_tokens=None,
            output_tokens=None,
        )
        self.assertIsNone(row.total_tokens)

    def test_incomplete_usage_is_rejected(self):
        with self.assertRaises(ValueError):
            replace(self.row, input_tokens=None)

    def test_invalid_latency_is_rejected(self):
        for value in (-1, float("nan"), float("inf"), True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    replace(self.row, latency_seconds=value)

    def test_invalid_counters_are_rejected(self):
        for value in (-1, True, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    replace(self.row, charged_tokens=value)

    def test_invalid_group_is_rejected(self):
        for field in ("route", "mode", "outcome"):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    replace(self.row, **{field: "unknown"})

    def test_inconsistent_contract_status_is_rejected(self):
        with self.assertRaises(ValueError):
            replace(self.row, contract_valid=False)

    def test_zero_calls_cannot_report_nonzero_usage(self):
        with self.assertRaises(ValueError):
            replace(self.row, provider_calls=0)

    def test_nearest_rank_percentile(self):
        self.assertEqual(
            nearest_rank(range(1, 101), 95), 95
        )
        self.assertEqual(nearest_rank([1, 2, 3], 95), 3)
        self.assertIsNone(nearest_rank([], 95))

    def test_invalid_percentile_is_rejected(self):
        for value in (0, -1, 101, float("nan"), True):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    nearest_rank([1, 2], value)

    def test_numeric_summary(self):
        result = summarize_numbers([1, 2, 3, 4, None])

        self.assertEqual(result["known_count"], 4)
        self.assertEqual(result["missing_count"], 1)
        self.assertEqual(result["mean"], 2.5)
        self.assertEqual(result["p50"], 2.5)
        self.assertEqual(result["p95"], 4)
        self.assertEqual(result["max"], 4)

    def test_all_missing_values(self):
        result = summarize_numbers([None, None])

        self.assertEqual(result["known_count"], 0)
        self.assertEqual(result["missing_count"], 2)

        for field in ("mean", "p50", "p95", "max"):
            self.assertIsNone(result[field])

    def test_failure_remains_in_aggregation(self):
        failed = replace(
            self.row,
            latency_seconds=2,
            outcome="timeout",
            contract_valid=False,
            input_tokens=None,
            output_tokens=None,
            charged_tokens=200,
        )

        result = summarize_scans([self.row, failed])

        self.assertEqual(result["scan_count"], 2)
        self.assertEqual(result["success_count"], 1)
        self.assertEqual(result["failure_count"], 1)
        self.assertEqual(result["failure_rate"], 0.5)
        self.assertEqual(result["contract_valid_count"], 1)
        self.assertEqual(result["outcome_counts"]["timeout"], 1)
        self.assertEqual(result["latency_seconds_all"]["max"], 2)
        self.assertEqual(
            result["latency_seconds_success"]["max"], 0.5
        )
        self.assertEqual(result["total_tokens"]["missing_count"], 1)
        self.assertEqual(result["charged_tokens"]["mean"], 160)

    def test_mixed_groups_are_rejected(self):
        with self.assertRaises(ValueError):
            summarize_scans([
                self.row,
                replace(self.row, mode="bilingual"),
            ])

    def test_empty_group_is_rejected(self):
        with self.assertRaises(ValueError):
            summarize_scans([])


if __name__ == "__main__":
    unittest.main(verbosity=2)
