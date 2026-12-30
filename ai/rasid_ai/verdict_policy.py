"""Assess a bound writer draft using explicit trusted local policies."""

from dataclasses import dataclass

from rasid_ai.errors import ServiceError
from rasid_ai.verdict_output import explanation_texts
from rasid_ai.writer_evidence import resolve_writer_citations


@dataclass(frozen=True)
class VerdictSupportDecision:
    """Assessment only; does not replace a verdict or calculate confidence."""

    evidence_sufficient: bool
    proposed_verdict_allowed: bool
    retained_reason_indices: tuple[int, ...]


def assess_verdict_support(
    snapshot, bound, *, evidence_is_sufficient, reason_is_supported,
):
    """Require local support checks; choose no threshold or confidence formula.

    These callbacks are trusted local application code, not provider clients.
    Fictional callbacks establish control flow only, not semantic quality.
    No policy may allow a non-Unsure verdict without evidence and reasons.
    """
    if (
        not callable(evidence_is_sufficient)
        or not callable(reason_is_supported)
    ):
        raise ServiceError("internal_error")

    # Reject cross-request references before invoking policies.
    resolve_writer_citations(snapshot, bound)
    evidence = snapshot.prompt_evidence()

    retained = []
    referenced_indices = set()
    failed = False
    sufficient = False

    try:
        for position, reason in enumerate(bound.draft.reasons):
            indices = reason.evidence_indices

            if not indices or any(
                type(index) is not int
                or not 0 <= index < len(evidence)
                for index in indices
            ):
                raise ValueError("Invalid evidence reference.")

            supported = True

            for text in explanation_texts(reason.text):
                referenced = [
                    dict(evidence[index]) for index in indices
                ]

                result = reason_is_supported(text, referenced)

                if type(result) is not bool:
                    raise ValueError("Invalid support policy result.")

                if not result:
                    supported = False
                    break

            if supported:
                retained.append(position)
                referenced_indices.update(indices)

        if retained and referenced_indices:
            selected = [
                dict(evidence[index])
                for index in sorted(referenced_indices)
            ]

            sufficient = evidence_is_sufficient(
                selected, bound.draft.verdict
            )

            if type(sufficient) is not bool:
                raise ValueError("Invalid sufficiency policy result.")

    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None

    allowed = bound.draft.verdict == "Unsure" or sufficient

    return VerdictSupportDecision(
        evidence_sufficient=sufficient,
        proposed_verdict_allowed=allowed,
        retained_reason_indices=tuple(retained),
    )
