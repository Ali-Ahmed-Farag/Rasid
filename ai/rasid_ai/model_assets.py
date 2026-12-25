"""Validate pinned embedding asset metadata before acquisition."""

import re
from dataclasses import dataclass

from rasid_ai.embeddings_config import EmbeddingsConfig


class ModelAssetError(ValueError):
    """Reject invalid or incompatible model asset metadata."""


@dataclass(frozen=True)
class ModelAsset:
    model_id: str
    revision: str
    model_slug: str
    license_id: str


def validate_model_asset(
    document: dict,
    config: EmbeddingsConfig,
) -> ModelAsset:
    """Validate internal asset metadata against shared configuration."""

    expected = {
        "modelId",
        "revision",
        "modelSlug",
        "license",
    }

    if type(document) is not dict or set(document) != expected:
        raise ModelAssetError("Invalid model asset metadata.")

    model_id = document["modelId"]
    revision = document["revision"]
    slug = document["modelSlug"]
    license_id = document["license"]

    if (
        type(model_id) is not str
        or re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9_-]*/"
            r"[A-Za-z0-9][A-Za-z0-9_-]*",
            model_id,
        ) is None
    ):
        raise ModelAssetError("Invalid model identifier.")

    if (
        type(revision) is not str
        or re.fullmatch(r"[a-f0-9]{40}", revision) is None
    ):
        raise ModelAssetError("A pinned commit revision is required.")

    if (
        type(slug) is not str
        or re.fullmatch(r"[a-z0-9-]+", slug) is None
    ):
        raise ModelAssetError("Invalid model slug.")

    if (
        type(license_id) is not str
        or re.fullmatch(
            r"[A-Za-z0-9][A-Za-z0-9.+-]{0,127}",
            license_id,
        ) is None
    ):
        raise ModelAssetError("Invalid license identifier.")

    if (
        model_id != config.model_id
        or slug != config.model_slug
        or revision != config.version
    ):
        raise ModelAssetError(
            "Model asset metadata does not match shared configuration."
        )

    return ModelAsset(
        model_id=model_id,
        revision=revision,
        model_slug=slug,
        license_id=license_id,
    )
