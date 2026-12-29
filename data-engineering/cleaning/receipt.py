"""Purpose-bound cleaning receipt for DE-T-030 (Phase 1B.2/1B.3).

This module is a dependency-free leaf (standard library only) so that both
the cleaning pipeline (supported producer) and the Qdrant ingestion boundary
(consumer) can depend on the typed result without import cycles:
``cleaning.pipeline`` and ``qdrant.ingestion`` both import from here, and
this module imports neither of them.

Trust model (integrity vs. authenticity):

- The producer token protects against *accidental* construction
  through the supported public API: ``CleaningResult(...)`` without the
  token raises, and the supported producer is the cleaning pipeline.
  The Qdrant ingestion boundary additionally re-validates every field
  (purpose, accepted source decision, patterns version, pipeline
  version, payloads) before any point is constructed or written.
- It is **not** cryptographic authenticity, and no protection against
  deliberate same-process bypass is claimed: an import-capable caller
  in the same Python process can access private module internals —
  module-private names in Python are convention, not a security
  boundary — e.g. ``from cleaning.receipt import _PRODUCER_TOKEN``
  succeeds and satisfies the constructor, or ``object.__new__`` can
  bypass ``__init__`` entirely. No signing key, keyed digest, or other
  authenticity contract exists in DE today, and none is invented here.
- There is deliberately **no serialization/deserialization path**: an
  unsigned JSON rendering of a receipt would prove nothing about origin
  and must not be trusted across processes. This module offers no
  ``from_dict``/``loads`` constructor. Cross-process authenticity would
  require an approved signing contract (not currently available).
- No record-content hashes or payload digests are carried: an unkeyed
  hash is not proof of trusted origin, and no approved contract requires
  one. Payload integrity in-process is provided by immutability plus
  defensive copies, and payload *validity* by ``validate_payload`` at
  ingestion time.

The receipt carries no raw input text beyond the cleaned payloads
themselves (which never include the input ``purpose`` field; the frozen
9-field payload contract is unchanged). Its ``repr`` is content-free.

Purpose-to-destination binding (Phase 1B.3, approved Backend 2 + Data
Science decisions) is a closed mapping from the existing purpose enum
to an abstract destination *kind* — no physical paths, collections, or
consumers are specified here beyond what the approved decisions state:

- ``kb`` → Qdrant Knowledge Base (via the approved ``claims_current``
  alias; the alias/collection binding itself lives in the Qdrant
  ingestion boundary, which is the single DE-owned writer entry point).
- ``baseline`` → versioned offline training artifacts and manifests.
- ``prompt_examples`` → approved versioned prompt artifacts/manifests.
- ``test_open`` → isolated read-only open evaluation dataset.
- ``test_egy`` → separate isolated read-only Egyptian evaluation dataset.

Only ``kb`` receipts may ever reach Qdrant. The other purposes stay
bound to their own artifact classes; no relabeling operation exists —
cross-purpose reuse requires separate authorized reprocessing and a
new receipt minted by the cleaning pipeline for that purpose.
"""

from __future__ import annotations

import copy
from enum import Enum
from types import MappingProxyType
from typing import Any

CLEANING_PIPELINE_VERSION = "de-cleaning-pipeline-v1"

# Producer token: ``cleaning.pipeline`` (same package) is the supported
# producer and presents this token only after its fail-closed
# gate/scrub/purpose checks have passed. The underscore name is a
# convention for the supported API only — it is NOT inaccessible and
# NOT a secret: any import-capable same-process code can import it.
# See the trust model above; no deliberate-bypass protection is claimed.
_PRODUCER_TOKEN = object()

_MAPPING_KEYS = ("payloads", "qualityReport", "lineage")


class DestinationKind(str, Enum):
    """Approved destination artifact class for a purpose (non-physical)."""

    QDRANT_KNOWLEDGE_BASE = "qdrant_knowledge_base"
    OFFLINE_TRAINING_ARTIFACTS = "offline_training_artifacts"
    PROMPT_ARTIFACTS = "prompt_artifacts"
    ISOLATED_READONLY_OPEN_EVALUATION = "isolated_readonly_open_evaluation_dataset"
    ISOLATED_READONLY_EGYPTIAN_EVALUATION = (
        "isolated_readonly_egyptian_evaluation_dataset"
    )


# Closed purpose → destination-kind mapping. Keys are exactly the
# existing purpose enum values owned by pipelines.manifests._PURPOSES;
# validation against that enum happens in the cleaning pipeline and at
# the ingestion boundary.
PURPOSE_DESTINATIONS = MappingProxyType(
    {
        "kb": DestinationKind.QDRANT_KNOWLEDGE_BASE,
        "baseline": DestinationKind.OFFLINE_TRAINING_ARTIFACTS,
        "prompt_examples": DestinationKind.PROMPT_ARTIFACTS,
        "test_open": DestinationKind.ISOLATED_READONLY_OPEN_EVALUATION,
        "test_egy": DestinationKind.ISOLATED_READONLY_EGYPTIAN_EVALUATION,
    }
)


def destination_kind_for_purpose(purpose: object) -> DestinationKind:
    """Return the approved destination kind for a purpose; fail closed."""

    if type(purpose) is not str or purpose not in PURPOSE_DESTINATIONS:
        raise ValueError("unknown purpose")
    return PURPOSE_DESTINATIONS[purpose]


def is_qdrant_purpose(purpose: object) -> bool:
    """True only for the single Qdrant-eligible purpose (``kb``)."""

    return (
        type(purpose) is str
        and PURPOSE_DESTINATIONS.get(purpose)
        is DestinationKind.QDRANT_KNOWLEDGE_BASE
    )


class CleaningResult:
    """Immutable, purpose-bound result of one successful cleaning batch.

    Produced by :func:`cleaning.pipeline.clean_records` after the source
    gate returned ``ACCEPTED`` (the supported producer path; see the
    module trust model — the token is not authenticity against
    deliberate same-process bypass). Binds the cleaned payloads to
    the execution purpose, the accepted source identity and revision
    (``sourceId``/``version`` of the registry record), the recomputed
    source decision, the PII patterns version actually used, and the
    cleaning pipeline version, together with the content-free quality
    report and processing lineage.

    Payloads and reports are deep-copied on construction and on every
    access, and attribute assignment is rejected, so neither the
    caller's input dictionaries nor dictionaries handed out by the
    properties can mutate the receipt after cleaning.
    """

    __slots__ = (
        "_purpose",
        "_source_id",
        "_source_version",
        "_source_decision",
        "_patterns_version",
        "_cleaning_pipeline_version",
        "_payloads",
        "_quality_report",
        "_lineage",
        "_producer_token",
    )

    def __init__(
        self,
        *,
        purpose: str,
        source_id: str,
        source_version: str,
        source_decision: str,
        patterns_version: str,
        cleaning_pipeline_version: str,
        payloads,
        quality_report: dict[str, Any],
        lineage: dict[str, Any],
        _producer_token: object = None,
    ) -> None:
        if _producer_token is not _PRODUCER_TOKEN:
            raise TypeError(
                "CleaningResult must be produced by cleaning.pipeline.clean_records"
            )
        for name, value in (
            ("purpose", purpose),
            ("source_id", source_id),
            ("source_version", source_version),
            ("source_decision", source_decision),
            ("patterns_version", patterns_version),
            ("cleaning_pipeline_version", cleaning_pipeline_version),
        ):
            if type(value) is not str or not value.strip():
                raise TypeError(f"CleaningResult {name} must be a non-empty string")
        if type(quality_report) is not dict or type(lineage) is not dict:
            raise TypeError("CleaningResult quality_report and lineage must be dicts")
        copied_payloads = tuple(copy.deepcopy(payload) for payload in payloads)
        for payload in copied_payloads:
            if type(payload) is not dict:
                raise TypeError("CleaningResult payloads must be dicts")
        object.__setattr__(self, "_purpose", purpose)
        object.__setattr__(self, "_source_id", source_id)
        object.__setattr__(self, "_source_version", source_version)
        object.__setattr__(self, "_source_decision", source_decision)
        object.__setattr__(self, "_patterns_version", patterns_version)
        object.__setattr__(
            self, "_cleaning_pipeline_version", cleaning_pipeline_version
        )
        object.__setattr__(self, "_payloads", copied_payloads)
        object.__setattr__(self, "_quality_report", copy.deepcopy(quality_report))
        object.__setattr__(self, "_lineage", copy.deepcopy(lineage))
        object.__setattr__(self, "_producer_token", _producer_token)

    def __setattr__(self, name: str, value: object) -> None:
        raise AttributeError("CleaningResult is immutable")

    def __delattr__(self, name: str) -> None:
        raise AttributeError("CleaningResult is immutable")

    @property
    def purpose(self) -> str:
        return self._purpose

    @property
    def source_id(self) -> str:
        return self._source_id

    @property
    def source_version(self) -> str:
        return self._source_version

    @property
    def source_decision(self) -> str:
        return self._source_decision

    @property
    def patterns_version(self) -> str:
        return self._patterns_version

    @property
    def cleaning_pipeline_version(self) -> str:
        return self._cleaning_pipeline_version

    @property
    def payloads(self) -> tuple[dict[str, Any], ...]:
        """Deep copies of the cleaned 9-field payloads (no ``purpose`` key)."""

        return tuple(copy.deepcopy(payload) for payload in self._payloads)

    @property
    def quality_report(self) -> dict[str, Any]:
        return copy.deepcopy(self._quality_report)

    @property
    def lineage(self) -> dict[str, Any]:
        return copy.deepcopy(self._lineage)

    def __getitem__(self, key: str) -> Any:
        """Compatibility access for the pre-receipt dict result shape."""

        if key == "payloads":
            return list(self.payloads)
        if key == "qualityReport":
            return self.quality_report
        if key == "lineage":
            return self.lineage
        raise KeyError(key)

    def __eq__(self, other: object) -> bool:
        if type(other) is not CleaningResult:
            return NotImplemented
        return (
            self._purpose == other._purpose
            and self._source_id == other._source_id
            and self._source_version == other._source_version
            and self._source_decision == other._source_decision
            and self._patterns_version == other._patterns_version
            and self._cleaning_pipeline_version
            == other._cleaning_pipeline_version
            and self._payloads == other._payloads
            and self._quality_report == other._quality_report
            and self._lineage == other._lineage
        )

    def __repr__(self) -> str:
        # Content-free: never renders payload text or report contents.
        return (
            "CleaningResult("
            f"purpose={self._purpose!r}, "
            f"source_id={self._source_id!r}, "
            f"source_version={self._source_version!r}, "
            f"source_decision={self._source_decision!r}, "
            f"patterns_version={self._patterns_version!r}, "
            f"cleaning_pipeline_version={self._cleaning_pipeline_version!r}, "
            f"payload_count={len(self._payloads)})"
        )


__all__ = [
    "CLEANING_PIPELINE_VERSION",
    "PURPOSE_DESTINATIONS",
    "CleaningResult",
    "DestinationKind",
    "destination_kind_for_purpose",
    "is_qdrant_purpose",
]
