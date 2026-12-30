"""DE-T-032: normalization, n-gram, and cosine similarity unit tests.

These synthetic strings test algorithm behavior only. They are NOT labeled
calibration pairs and are never used to compute recall or approve a threshold.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from duplicates import (  # noqa: E402
    NORMALIZATION_VERSION,
    cosine_similarity,
    exact_normalized_match,
    normalize_for_comparison,
    ngram_similarity,
)
from duplicates.ngram import (  # noqa: E402
    NGRAM_ALGORITHM_VERSION,
    NGRAM_DEFAULT_N,
    character_ngrams,
)


class NormalizationTests(unittest.TestCase):
    def test_equivalent_normalized_values(self):
        cases = (
            ("  Hello,   WORLD!  ", "hello world"),
            ("أهلاً", "اهلا"),  # hamza/diacritics/casefold comparison only
            ("١٢٣", "123"),
            ("a\u0640b", "ab"),
            ("x\u200by", "xy"),
            ("a‑b", "ab"),
            ("ＡＢＣ", "abc"),
        )
        for first, second in cases:
            with self.subTest(first=first, second=second):
                self.assertTrue(exact_normalized_match(first, second))
                self.assertEqual(
                    normalize_for_comparison(first),
                    normalize_for_comparison(second),
                )

    def test_distinct_values_and_determinism(self):
        self.assertFalse(exact_normalized_match("abc", "abd"))
        self.assertEqual(normalize_for_comparison("a b"), normalize_for_comparison("a b"))
        self.assertTrue(NORMALIZATION_VERSION)

    def test_input_not_mutated_and_type_rejected(self):
        original = "  A\u0640B  "
        normalize_for_comparison(original)
        self.assertEqual(original, "  A\u0640B  ")
        for value in (None, 123, b"abc"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    normalize_for_comparison(value)


class NgramSimilarityTests(unittest.TestCase):
    def test_exact_near_unrelated_and_empty(self):
        self.assertAlmostEqual(ngram_similarity("hello world", "Hello, WORLD!"), 1.0)
        self.assertGreater(
            ngram_similarity("hello world", "hello wor ld"),
            ngram_similarity("hello world", "completely unrelated"),
        )
        self.assertAlmostEqual(ngram_similarity("", ""), 0.0)
        self.assertAlmostEqual(ngram_similarity("hello", ""), 0.0)
        self.assertAlmostEqual(ngram_similarity("abcd", "abcd", n=4), 1.0)

    def test_short_strings_and_n_bounds(self):
        self.assertEqual(dict(character_ngrams("ab", NGRAM_DEFAULT_N)), {"ab": 1})
        self.assertEqual(dict(character_ngrams("", 1)), {})
        for bad_n in (0, -1, 9, 1.5, True, "5"):
            with self.subTest(n=bad_n):
                with self.assertRaises(ValueError):
                    ngram_similarity("abc", "abc", bad_n)

    def test_boundary_and_version_metadata(self):
        value = ngram_similarity("abcdef", "abcdeg", n=3)
        self.assertGreaterEqual(value, 0.0)
        self.assertLessEqual(value, 1.0)
        self.assertTrue(NGRAM_ALGORITHM_VERSION)


class CosineSimilarityTests(unittest.TestCase):
    def test_known_vectors(self):
        self.assertAlmostEqual(cosine_similarity([1, 0], [1, 0]), 1.0)
        self.assertAlmostEqual(cosine_similarity([1, 0], [0, 1]), 0.0)
        self.assertAlmostEqual(cosine_similarity([1, 0], [-1, 0]), -1.0)

    def test_invalid_vectors_fail_closed(self):
        invalid = (
            ([], []),
            ([0, 0], [1, 2]),
            ([1, 2], [1]),
            ([1, float("nan")], [1, 2]),
            ([1, float("inf")], [1, 2]),
            (["1", 2], [1, 2]),
            ([True, 0], [1, 2]),
            ("12", [1, 2]),
        )
        for first, second in invalid:
            with self.subTest(first=first, second=second):
                with self.assertRaises(ValueError):
                    cosine_similarity(first, second)


if __name__ == "__main__":
    unittest.main()
