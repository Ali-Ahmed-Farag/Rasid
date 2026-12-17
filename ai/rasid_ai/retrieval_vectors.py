"""Verify retrieval dimensions and numeric query vectors."""

import math

from rasid_ai.embeddings_config import (
    EmbeddingsConfig,
    verify_vector_size,
)


class RetrievalValidationError(ValueError):
    """Reject invalid retrieval data without exposing content."""

    def __init__(self):
        super().__init__("Retrieval data validation failed.")


def verify_retrieval_dimensions(
    config: EmbeddingsConfig,
    *,
    model_dimension: int,
    collection_dimension: int,
) -> None:
    """Require dimensions obtained from the loaded model and active alias.

    Call during startup. Callers must not substitute the configured size for
    actual model/collection metadata.
    """
    verify_vector_size(config, model_dimension)
    verify_vector_size(config, collection_dimension)


def validate_query_vector(
    vector: list[float],
    *,
    config: EmbeddingsConfig,
) -> tuple[float, ...]:
    """Validate and detach dense values without normalization or logging."""
    failed = False
    result = None
    try:
        if type(vector) is not list:
            raise ValueError("Invalid vector container.")
        verify_vector_size(config, len(vector))

        values = []
        for value in vector:
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError("Invalid vector value.")
            values.append(float(value))
        result = tuple(values)
    except Exception:
        failed = True

    if failed:
        raise RetrievalValidationError() from None
    return result
