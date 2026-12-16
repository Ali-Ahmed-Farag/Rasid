"""Read shared embedding configuration without modifying it."""

import json
from dataclasses import dataclass
from pathlib import Path


class EmbeddingsConfigError(ValueError):
    """Indicate an invalid or incompatible embedding configuration."""


@dataclass(frozen=True)
class EmbeddingsConfig:
    model_slug: str
    vector_size: int


def load_embeddings_config(path: Path) -> EmbeddingsConfig:
    """Read established fields while preserving ownership of the shared file."""
    try:
        with path.open(encoding="utf-8") as stream:
            document = json.load(stream)
    except (OSError, UnicodeError, ValueError):
        raise EmbeddingsConfigError(
            "Embedding configuration could not be loaded."
        ) from None

    if not isinstance(document, dict):
        raise EmbeddingsConfigError("Embedding configuration must be an object.")

    model_slug = document.get("modelSlug")
    vector_size = document.get("vectorSize")

    if not isinstance(model_slug, str) or not model_slug.strip():
        raise EmbeddingsConfigError("A nonempty modelSlug is required.")

    if type(vector_size) is not int or vector_size <= 0:
        raise EmbeddingsConfigError("vectorSize must be a positive integer.")

    return EmbeddingsConfig(model_slug=model_slug, vector_size=vector_size)


def verify_vector_size(config: EmbeddingsConfig, actual_size: int) -> None:
    """Reject dimensions that differ from the loaded model or collection."""
    if type(actual_size) is not int or actual_size <= 0:
        raise EmbeddingsConfigError("Actual vector size must be a positive integer.")

    if actual_size != config.vector_size:
        raise EmbeddingsConfigError("Embedding vector size mismatch.")
