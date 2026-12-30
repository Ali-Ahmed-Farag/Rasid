"""Unified duplicate-detection engine for DE-T-032.

Combines exact-normalized, character n-gram, and optional externally
supplied vector/cosine evidence. It does NOT generate embeddings, approve a
production threshold, or claim final calibration. Near-duplicate results are
always classified as candidates; only exact-normalized equality is reported
as an exact duplicate.

The 0.90 constant is the documented *temporary* build-blocking heuristic
from Design §6 / DE-T-032. It must not be treated as a final approved
threshold before real labeled-pair calibration (≥95% recall).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from .cosine import COSINE_ALGORITHM_VERSION, cosine_similarity
from .exact import NORMALIZATION_VERSION, exact_normalized_match, normalize_for_comparison
from .ngram import NGRAM_ALGORITHM_VERSION, ngram_similarity

ENGINE_VERSION = "de-duplicate-engine-v1"
TEMPORARY_NEAR_DUPLICATE_THRESHOLD = 0.90
THRESHOLD_STATUS = "temporary_unapproved"
MIN_FINAL_RECALL = 0.95


class DuplicateEngineError(ValueError):
    """Invalid or incomplete duplicate-comparison input."""


def _validate_threshold(value: object) -> float:
    if type(value) is bool or not isinstance(value, (int, float)):
        raise DuplicateEngineError("near_threshold must be a finite number")
    number = float(value)
    if not math.isfinite(number) or not 0.0 <= number <= 1.0:
        raise DuplicateEngineError("near_threshold must be within [0, 1]")
    return number


def compare_records(
    first: str,
    second: str,
    *,
    vector_pair: tuple[Sequence[float], Sequence[float]] | None = None,
    near_threshold: float = TEMPORARY_NEAR_DUPLICATE_THRESHOLD,
    expected_dimension: int | None = None,
) -> dict[str, Any]:
    """Return deterministic, content-free comparison evidence for two records."""

    threshold = _validate_threshold(near_threshold)
    if type(first) is not str or type(second) is not str:
        raise DuplicateEngineError("records must be strings")
    if len(normalize_for_comparison(first)) == 0 or len(normalize_for_comparison(second)) == 0:
        raise DuplicateEngineError("empty normalized comparison text")

    exact = exact_normalized_match(first, second)
    ngram = ngram_similarity(first, second)
    methods: dict[str, float] = {"exact": 1.0 if exact else 0.0, "ngram": ngram}

    if vector_pair is not None:
        if (
            type(vector_pair) is not tuple
            or len(vector_pair) != 2
        ):
            raise DuplicateEngineError("vector_pair must be a two-element tuple")
        try:
            methods["cosine"] = cosine_similarity(
                vector_pair[0],
                vector_pair[1],
                expected_dimension=expected_dimension,
            )
        except ValueError as exc:
            raise DuplicateEngineError("invalid vector_pair") from None

    if exact:
        classification = "exact_duplicate"
    elif any(score >= threshold for name, score in methods.items() if name != "exact"):
        classification = "candidate_near_duplicate"
    else:
        classification = "non_duplicate"

    return {
        "engineVersion": ENGINE_VERSION,
        "normalizationVersion": NORMALIZATION_VERSION,
        "ngramAlgorithmVersion": NGRAM_ALGORITHM_VERSION,
        "cosineAlgorithmVersion": COSINE_ALGORITHM_VERSION if vector_pair is not None else None,
        "nearThreshold": threshold,
        "expectedVectorDimension": expected_dimension,
        "thresholdStatus": THRESHOLD_STATUS,
        "classification": classification,
        "methodScores": methods,
        "confirmedByCalibration": False,
    }


def compare_batch(
    records: Sequence[str],
    *,
    vectors: Mapping[int, Sequence[float]] | None = None,
    near_threshold: float = TEMPORARY_NEAR_DUPLICATE_THRESHOLD,
    expected_dimension: int | None = None,
) -> dict[str, Any]:
    """Compare every unique pair in a deterministic order; return safe evidence."""

    if isinstance(records, (str, bytes)) or not isinstance(records, Sequence) or not records:
        raise DuplicateEngineError("records must be a non-empty sequence of strings")
    if any(type(record) is not str for record in records):
        raise DuplicateEngineError("records must be strings")

    pairs: list[dict[str, Any]] = []
    counts = {
        "exact_duplicate": 0,
        "candidate_near_duplicate": 0,
        "non_duplicate": 0,
    }
    for left in range(len(records)):
        for right in range(left + 1, len(records)):
            vector_pair = None
            if vectors is not None:
                if left not in vectors or right not in vectors:
                    raise DuplicateEngineError("missing vector for a record pair")
                vector_pair = (vectors[left], vectors[right])
            result = compare_records(
                records[left],
                records[right],
                vector_pair=vector_pair,
                near_threshold=near_threshold,
                expected_dimension=expected_dimension,
            )
            counts[result["classification"]] += 1
            pairs.append(
                {
                    "left": left,
                    "right": right,
                    "classification": result["classification"],
                    "methodScores": result["methodScores"],
                }
            )

    return {
        "engineVersion": ENGINE_VERSION,
        "normalizationVersion": NORMALIZATION_VERSION,
        "thresholdStatus": THRESHOLD_STATUS,
        "nearThreshold": _validate_threshold(near_threshold),
        "pairCount": len(pairs),
        "counts": counts,
        "pairs": pairs,
    }


__all__ = [
    "ENGINE_VERSION",
    "MIN_FINAL_RECALL",
    "TEMPORARY_NEAR_DUPLICATE_THRESHOLD",
    "THRESHOLD_STATUS",
    "DuplicateEngineError",
    "compare_batch",
    "compare_records",
]
