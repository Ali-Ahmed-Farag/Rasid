"""Assess a bound writer draft using explicit trusted local policies."""

from dataclasses import dataclass

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.verdict_output import explanation_texts
from rasid_ai.writer_evidence import resolve_writer_citations


@dataclass(frozen=True)
class VerdictSupportDecision:
    """Assessment only; does not replace a verdict or calculate confidence."""

    evidence_sufficient: bool
    proposed_verdict_allowed: bool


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

    # Verify request binding before any policy sees evidence.
    resolve_writer_citations(snapshot, bound)
    evidence = snapshot.prompt_evidence()
    failed = False
    unsupported = False
    sufficient = None
    try:
        for reason in bound.draft.reasons:
            for text in explanation_texts(reason.text):
                referenced = [
                    dict(evidence[index])
                    for index in reason.evidence_indices
                ]
                supported = reason_is_supported(text, referenced)
                if type(supported) is not bool:
                    raise ValueError("Invalid support policy result.")
                if not supported:
                    unsupported = True
                    break

            if unsupported:
                break

        if not unsupported:
            sufficient = evidence_is_sufficient(
                [dict(item) for item in evidence], bound.draft.verdict
            )
            if type(sufficient) is not bool:
                raise ValueError("Invalid sufficiency policy result.")
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    if unsupported:
        raise InvalidModelOutput() from None

    sufficient = sufficient and bool(evidence) and bool(bound.draft.reasons)
    allowed = bound.draft.verdict == "Unsure" or sufficient
    return VerdictSupportDecision(sufficient, allowed)
