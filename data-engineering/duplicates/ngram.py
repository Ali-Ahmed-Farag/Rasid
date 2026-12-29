"""Deterministic character n-gram similarity (DE-T-032).

Algorithm (local, versioned): NFKC/casefold/punctuation-free normalized text
is converted to a multiset of overlapping character n-grams with n=5 by
default. Similarity is the multiset Dice coefficient
``2 * |intersection| / (|A| + |B|)`` in [0, 1].

Limitations: bag-of-ngrams ignores sequence order beyond n characters,
handles strings shorter than n as a single whole-string gram, and is a
lexical heuristic. It is not semantic duplicate proof and does not by itself
establish a production threshold.
"""

from __future__ import annotations

from collections import Counter

from .exact import normalize_for_comparison

NGRAM_ALGORITHM_VERSION = "char-ngram-dice-v1"
NGRAM_DEFAULT_N = 5
_MIN_N = 1
_MAX_N = 8


def _validate_n(n: int) -> int:
    if type(n) is not int or not _MIN_N <= n <= _MAX_N:
        raise ValueError("n must be an integer between 1 and 8")
    return n


def character_ngrams(text: str, n: int = NGRAM_DEFAULT_N) -> Counter[str]:
    """Return the deterministic multiset of character n-grams for ``text``."""

    _validate_n(n)
    value = normalize_for_comparison(text)
    if not value:
        return Counter()
    if len(value) < n:
        return Counter({value: 1})
    return Counter(value[index : index + n] for index in range(len(value) - n + 1))


def ngram_similarity(first: str, second: str, n: int = NGRAM_DEFAULT_N) -> float:
    """Compute multiset Dice similarity over character n-grams."""

    left = character_ngrams(first, n)
    right = character_ngrams(second, n)
    total = sum(left.values()) + sum(right.values())
    if total == 0:
        return 0.0
    overlap = sum((left & right).values())
    return (2.0 * overlap) / total


__all__ = [
    "NGRAM_ALGORITHM_VERSION",
    "NGRAM_DEFAULT_N",
    "character_ngrams",
    "ngram_similarity",
]
