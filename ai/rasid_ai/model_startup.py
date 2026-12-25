"""Initialize verified local model dependencies."""

from pathlib import Path
from collections.abc import Callable
from dataclasses import dataclass

from rasid_ai.app import RuntimeState
from rasid_ai.embeddings_config import EmbeddingsConfig
from rasid_ai.embedding_loader import (
    LoadedEmbedding,
    load_offline_embedding,
    PROBE_TEXTS,
)
from rasid_ai.fetch_models_cli import load_manifest
from rasid_ai.ocr_assets import verify_ocr_assets
from rasid_ai.ocr_initialization import OCR_CHECKSUMS


class ModelStartupError(RuntimeError):
    """Reject unsuccessful model startup."""


@dataclass(frozen=True, repr=False)
class InitializedModels:
    embedding: LoadedEmbedding
    ocr_path: Path
    runtime: RuntimeState


def initialize_models(
    config: EmbeddingsConfig,
    *,
    manifest_path: Path,
    model_root: Path,
    ocr_path: Path,
    embedding_factory: Callable,
    ocr_probe: Callable,
) -> InitializedModels:
    """Initialize verified model assets without external providers."""

    try:
        asset, expected = load_manifest(
            manifest_path, config
        )

        snapshot = (
            model_root
            / f"{asset.model_slug}-{asset.revision}"
        )

        verified_ocr = verify_ocr_assets(
            ocr_path, OCR_CHECKSUMS
        )

        if ocr_probe(verified_ocr) is not True:
            raise ValueError("OCR startup probe failed.")

        embedding = load_offline_embedding(
            config,
            asset,
            root=snapshot,
            expected=expected,
            factory=embedding_factory,
        )

        actual_vector_size = len(
            embedding.encode(PROBE_TEXTS[0])
        )

        runtime = RuntimeState(
            actual_vector_size=actual_vector_size,
            embeddings_available=True,
            ocr_available=True,
            qdrant_available=False,
            provider_available=False,
        )

        return InitializedModels(
            embedding=embedding,
            ocr_path=verified_ocr,
            runtime=runtime,
        )

    except Exception:
        raise ModelStartupError(
            "Model dependency initialization failed."
        ) from None
