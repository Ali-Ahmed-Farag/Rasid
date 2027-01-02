"""DE-T-030 deterministic cleaning, normalization, and quality pipeline.

Composes the existing source registry/gate (DE-T-020), PII scrub (DE-T-050),
and Qdrant payload contract (DE-T-060) into one fail-closed build boundary.
Inputs are never mutated. No quarantine, retention, or deletion policy is
invented; rejected/deferred records are simply never emitted as build output.
"""

from .pipeline import (
    CLEANING_PIPELINE_VERSION,
    CleaningPipelineError,
    CleaningResult,
    clean_records,
    validate_content_record,
)

__all__ = [
    "CLEANING_PIPELINE_VERSION",
    "CleaningPipelineError",
    "CleaningResult",
    "clean_records",
    "validate_content_record",
]
