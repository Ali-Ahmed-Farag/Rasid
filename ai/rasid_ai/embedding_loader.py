"""Load verified local embedding assets through an explicit adapter."""

import math

from pathlib import Path
from collections.abc import Callable
from dataclasses import dataclass

from rasid_ai.embeddings_config import EmbeddingsConfig
from rasid_ai.model_assets import ModelAsset
from rasid_ai.model_acquisition import verify_snapshot


PROBE_TEXTS = (
    "This is a synthetic verification sentence.",
    "هذا نص تجريبي للتحقق من النموذج.",
    "اختبار عربي English embedding test.",
)


class EmbeddingLoadError(RuntimeError):
    """Indicate unsuccessful embedding model initialization."""


def validate_vector(vector, expected_size):
    """Validate a dense, finite and nonzero embedding vector."""

    if type(vector) not in (list, tuple):
        raise ValueError("Invalid embedding vector.")

    if len(vector) != expected_size:
        raise ValueError("Embedding dimension mismatch.")

    if any(
        type(value) not in (int, float)
        or not math.isfinite(value)
        for value in vector
    ):
        raise ValueError("Invalid embedding values.")

    if not any(value != 0 for value in vector):
        raise ValueError("Empty embedding signal.")

    return tuple(float(value) for value in vector)


@dataclass(frozen=True, repr=False)
class LoadedEmbedding:
    model_slug: str
    vector_size: int
    encoder: Callable

    def encode(self, text: str) -> tuple[float, ...]:
        """Return a validated embedding without logging input text."""

        try:
            if type(text) is not str or not text.strip():
                raise ValueError("Invalid embedding input.")

            text.encode("utf-8")

            return validate_vector(
                self.encoder(text),
                self.vector_size,
            )

        except Exception:
            raise EmbeddingLoadError(
                "Embedding generation failed."
            ) from None


def load_offline_embedding(
    config: EmbeddingsConfig,
    asset: ModelAsset,
    *,
    root: Path,
    expected: dict[str, str],
    factory: Callable,
) -> LoadedEmbedding:
    """Verify local assets before constructing an embedding encoder."""

    try:
        if (
            asset.model_id != config.model_id
            or asset.model_slug != config.model_slug
            or asset.revision != config.version
        ):
            raise ValueError("Embedding identity mismatch.")

        if (
            type(config.vector_size) is not int
            or config.vector_size <= 0
        ):
            raise ValueError("Invalid configured dimension.")

        verify_snapshot(root, expected)

        encoder = factory(
            model_path=root.resolve(),
            local_files_only=True,
            trust_remote_code=False,
            device="cpu",
        )

        if not callable(encoder):
            raise ValueError("Invalid embedding encoder.")

        loaded = LoadedEmbedding(
            model_slug=config.model_slug,
            vector_size=config.vector_size,
            encoder=encoder,
        )

        for text in PROBE_TEXTS:
            loaded.encode(text)

        return loaded

    except Exception:
        raise EmbeddingLoadError(
            "Offline embedding initialization failed."
        ) from None
