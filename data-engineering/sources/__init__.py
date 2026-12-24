"""Local Data Engineering source registry and acceptance gate (DE-T-020, slice 1).

Provisional DE-local implementation only: this is not a shared repository
layout, API, or database schema. The shared layout remains governed by
TD-AI-02, which is still open. No real source is accepted by this slice;
candidate sources remain NOT_VERIFIED until DE-T-021 evidence exists.
"""

from .registry import REGISTRY_SCHEMA_VERSION

__all__ = ["REGISTRY_SCHEMA_VERSION"]
