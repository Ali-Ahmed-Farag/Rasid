"""DE-T-032 deterministic duplicate comparison primitives.

Comparison-only normalization, character n-gram similarity, and cosine
similarity. This package does NOT generate embeddings, use Test Sets,
select a production threshold, or claim final calibration approval.
"""

from .cosine import COSINE_ALGORITHM_VERSION, cosine_similarity
from .exact import NORMALIZATION_VERSION, exact_normalized_match, normalize_for_comparison
from .ngram import (
    NGRAM_ALGORITHM_VERSION,
    NGRAM_DEFAULT_N,
    character_ngrams,
    ngram_similarity,
)

__all__ = [
    "COSINE_ALGORITHM_VERSION",
    "NGRAM_ALGORITHM_VERSION",
    "NGRAM_DEFAULT_N",
    "NORMALIZATION_VERSION",
    "character_ngrams",
    "cosine_similarity",
    "exact_normalized_match",
    "normalize_for_comparison",
    "ngram_similarity",
]
