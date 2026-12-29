"""DE-T-032 deterministic duplicate comparison primitives.

Comparison-only normalization, character n-gram similarity, and cosine
similarity. This package does NOT generate embeddings, use Test Sets,
select a production threshold, or claim final calibration approval.
"""

from .approval import (
    ApprovalBindingError,
    canonical_report_bytes,
    canonical_report_digest,
    verify_approval_binding,
)
from .config import (
    AuthoritativeConfigError,
    authoritative_embedding_config,
    authoritative_model_identity,
    authoritative_vector_size,
)
from .calibration import (
    CALIBRATION_FRAMEWORK_VERSION,
    CalibrationError,
    evaluate_labeled_pairs,
    require_approved_calibration,
)
from .cosine import COSINE_ALGORITHM_VERSION, cosine_similarity
from .exact import NORMALIZATION_VERSION, exact_normalized_match, normalize_for_comparison
from .ngram import (
    NGRAM_ALGORITHM_VERSION,
    NGRAM_DEFAULT_N,
    character_ngrams,
    ngram_similarity,
)

__all__ = [
    "ApprovalBindingError",
    "AuthoritativeConfigError",
    "CALIBRATION_FRAMEWORK_VERSION",
    "COSINE_ALGORITHM_VERSION",
    "CalibrationError",
    "NGRAM_ALGORITHM_VERSION",
    "NGRAM_DEFAULT_N",
    "NORMALIZATION_VERSION",
    "character_ngrams",
    "cosine_similarity",
    "authoritative_embedding_config",
    "canonical_report_bytes",
    "canonical_report_digest",
    "authoritative_model_identity",
    "authoritative_vector_size",
    "evaluate_labeled_pairs",
    "exact_normalized_match",
    "normalize_for_comparison",
    "ngram_similarity",
    "require_approved_calibration",
    "verify_approval_binding",
]
