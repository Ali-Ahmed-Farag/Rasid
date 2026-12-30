"""DE-T-032: unified duplicate-engine behavior and evidence tests."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from duplicates.engine import (  # noqa: E402
    ENGINE_VERSION,
    TEMPORARY_NEAR_DUPLICATE_THRESHOLD,
    THRESHOLD_STATUS,
    DuplicateEngineError,
    compare_batch,
    compare_records,
)


class CompareRecordsTests(unittest.TestCase):
    def test_exact_normalized_duplicate(self):
        result = compare_records("  Hello, WORLD! ", "hello world")
        self.assertEqual(result["classification"], "exact_duplicate")
        self.assertAlmostEqual(result["methodScores"]["exact"], 1.0)
        self.assertEqual(result["engineVersion"], ENGINE_VERSION)
        self.assertEqual(result["thresholdStatus"], THRESHOLD_STATUS)
        self.assertFalse(result["confirmedByCalibration"])
        self.assertIsNone(result["cosineAlgorithmVersion"])

    def test_candidate_near_duplicate_and_non_duplicate(self):
        near = compare_records("hello world", "hello worlds", near_threshold=0.90)
        self.assertEqual(near["classification"], "candidate_near_duplicate")
        far = compare_records("hello world", "unrelated topic", near_threshold=0.90)
        self.assertEqual(far["classification"], "non_duplicate")

    def test_threshold_boundary_and_flash_false_positive_control(self):
        # A high threshold prevents a weak lexical overlap from becoming a candidate.
        strict = compare_records("hello world", "hello there", near_threshold=1.0)
        self.assertEqual(strict["classification"], "non_duplicate")
        permissive = compare_records("hello world", "hello there", near_threshold=0.0)
        self.assertEqual(permissive["classification"], "candidate_near_duplicate")
        self.assertEqual(TEMPORARY_NEAR_DUPLICATE_THRESHOLD, 0.90)

    def test_vector_evidence_can_promote_to_candidate(self):
        result = compare_records(
            "alpha one",
            "completely different text",
            vector_pair=([1.0, 0.0], [0.99, 0.01]),
            near_threshold=0.90,
        )
        self.assertEqual(result["classification"], "candidate_near_duplicate")
        self.assertAlmostEqual(result["methodScores"]["cosine"], 0.9999, places=3)
        self.assertTrue(result["cosineAlgorithmVersion"])

    def test_invalid_inputs_fail_closed(self):
        cases = (
            (None, "abc", {}),
            ("abc", 123, {}),
            ("", "abc", {}),
            ("   ", "abc", {}),
            ("abc", "def", {"near_threshold": 1.5}),
            ("abc", "def", {"near_threshold": float("nan")}),
            ("abc", "def", {"vector_pair": ([1.0], [1.0, 2.0])}),
            ("abc", "def", {"vector_pair": ([0.0], [1.0])}),
            ("abc", "def", {"vector_pair": ([1.0],)}),
        )
        for first, second, kwargs in cases:
            with self.subTest(first=first, second=second, kwargs=kwargs):
                with self.assertRaises(DuplicateEngineError):
                    compare_records(first, second, **kwargs)


class CompareBatchTests(unittest.TestCase):
    def test_deterministic_counts_and_missing_vectors_fail(self):
        records = ["hello", "Hello!", "unrelated"]
        first = compare_batch(records)
        second = compare_batch(records)
        self.assertEqual(first, second)
        self.assertEqual(first["pairCount"], 3)
        self.assertEqual(first["counts"]["exact_duplicate"], 1)
        self.assertEqual([pair["left"] for pair in first["pairs"]], [0, 0, 1])

        with self.assertRaises(DuplicateEngineError):
            compare_batch(records, vectors={0: [1.0]})
        with self.assertRaises(DuplicateEngineError):
            compare_batch([])
        with self.assertRaises(DuplicateEngineError):
            compare_batch("not a sequence")


if __name__ == "__main__":
    unittest.main()
