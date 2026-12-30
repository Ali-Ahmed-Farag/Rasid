"""Pure cosine similarity computation (DE-T-032).

This module separates vector comparison from embedding generation. It does
not load a model, generate vectors, choose dimensions, or approve any model
identity or threshold.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

COSINE_ALGORITHM_VERSION = "cosine-dot-norm-v1"


def _validate_vector(vector: object, label: str) -> tuple[float, ...]:
    if isinstance(vector, (str, bytes, bytearray)) or not isinstance(vector, Sequence):
        raise ValueError(f"{label} must be a sequence of finite numbers")
    values: list[float] = []
    for item in vector:
        if type(item) is bool or not isinstance(item, (int, float)):
            raise ValueError(f"{label} contains a non-numeric value")
        number = float(item)
        if not math.isfinite(number):
            raise ValueError(f"{label} contains a non-finite value")
        values.append(number)
    if not values:
        raise ValueError(f"{label} must not be empty")
    return tuple(values)


def cosine_similarity(
    first: Sequence[float],
    second: Sequence[float],
    *,
    expected_dimension: int | None = None,
) -> float:
    """Return cosine similarity in [-1, 1] for two non-zero equal-length vectors."""

    left = _validate_vector(first, "first")
    right = _validate_vector(second, "second")
    if expected_dimension is not None:
        if (
            type(expected_dimension) is not int
            or expected_dimension <= 0
        ):
            raise ValueError("expected_dimension must be a positive integer")
        if len(left) != expected_dimension or len(right) != expected_dimension:
            raise ValueError("vector dimensions differ from expected_dimension")
    if len(left) != len(right):
        raise ValueError("vectors must have equal dimensions")
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0.0 or right_norm == 0.0:
        raise ValueError("zero vectors have undefined cosine similarity")
    return max(-1.0, min(1.0, dot / (left_norm * right_norm)))


__all__ = ["COSINE_ALGORITHM_VERSION", "cosine_similarity"]
