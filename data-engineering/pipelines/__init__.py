"""DE-owned pipelines execution layer (DE-T-070).

Reusable business logic, a standalone CLI, and structured, content-free run
evidence. The CLI is the execution surface; any orchestrator (Prefect) must
be a thin wrapper that calls the same functions. Nothing in this package
performs network access except an explicitly configured SQL Server
repository used by the backfill command.
"""

from .manifests import (
    ManifestError,
    ManifestVerificationError,
    verify_manifests,
    verify_manifest_data,
)
from .runlog import RunLogger, build_evidence

__all__ = [
    "ManifestError",
    "ManifestVerificationError",
    "RunLogger",
    "build_evidence",
    "verify_manifest_data",
    "verify_manifests",
]
