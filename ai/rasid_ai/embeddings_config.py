"""Read shared embedding configuration without modifying it."""

import json
import re
from dataclasses import dataclass
from pathlib import Path


class EmbeddingsConfigError(ValueError):
    """Indicate an invalid or incompatible embedding configuration."""


@dataclass(frozen=True)
class EmbeddingsConfig:
    model_slug: str
    vector_size: int
    model_id: str
    version: str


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

    model_id = document.get("modelId")
    version = document.get("version")
    model_slug = document.get("modelSlug")
    vector_size = document.get("vectorSize")

    for name, value in (("modelId", model_id), ("version", version)):
        if not isinstance(value, str) or not value.strip():
            raise EmbeddingsConfigError(f"A nonempty {name} is required.")

    if (
        not isinstance(model_slug, str)
        or re.fullmatch(r"[a-z0-9-]+", model_slug) is None
    ):
        raise EmbeddingsConfigError("Invalid modelSlug format.")

    if type(vector_size) is not int or vector_size <= 0:
        raise EmbeddingsConfigError("vectorSize must be a positive integer.")

    return EmbeddingsConfig(
        model_slug=model_slug,
        vector_size=vector_size,
        model_id=model_id,
        version=version,
    )


def verify_vector_size(config: EmbeddingsConfig, actual_size: int) -> None:
    """Reject dimensions that differ from the loaded model or collection."""
    if type(actual_size) is not int or actual_size <= 0:
        raise EmbeddingsConfigError("Actual vector size must be a positive integer.")

    if actual_size != config.vector_size:
        raise EmbeddingsConfigError("Embedding vector size mismatch.")
