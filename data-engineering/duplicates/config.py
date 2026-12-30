"""Authoritative embedding identity/dimension binding for DE-T-032.

Reads the existing DE-owned candidate-config loader
(:func:`sources.embedding_candidate.load_candidate_config`) over the shared
`config/embeddings.json` (partial TD-AI-02 approval for the config and mount
contract). This module does not duplicate model IDs, revisions, or vector
sizes, and it does not approve a production model.
"""

from __future__ import annotations

from pathlib import Path

from sources.embedding_candidate import CandidateConfig, load_candidate_config


class AuthoritativeConfigError(ValueError):
    """The authoritative embedding configuration could not be loaded."""


def authoritative_embedding_config(path: str | Path | None = None) -> CandidateConfig:
    """Return the validated authoritative embedding configuration."""

    try:
        return load_candidate_config(path)
    except Exception as exc:
        raise AuthoritativeConfigError("authoritative embedding config unavailable") from None


def authoritative_model_identity(config: CandidateConfig) -> dict[str, str]:
    """Return the calibration-compatible model identity for ``config``."""

    return {"modelId": config.model_id, "revision": config.version}


def authoritative_vector_size(config: CandidateConfig) -> int:
    """Return the authoritative expected vector dimension for ``config``."""

    return config.vector_size


__all__ = [
    "AuthoritativeConfigError",
    "authoritative_embedding_config",
    "authoritative_model_identity",
    "authoritative_vector_size",
]
