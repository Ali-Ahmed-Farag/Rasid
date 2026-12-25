"""Assemble policy-checked writer fields with request-bound citations."""

from dataclasses import dataclass

from rasid_ai.response_assembler import assemble_response
from rasid_ai.verdict_output import explanation_payload
from rasid_ai.verdict_policy import assess_verdict_support
from rasid_ai.writer_evidence import resolve_writer_citations


class EvidenceInsufficient(Exception):
    """Signal that the proposed verdict needs an explicit abstention path.

    This is internal control flow, not a new public error code.
    Confidence, replacement wording and writer-failure fallback remain
    caller responsibilities under the pending decisions.
    """

    def __init__(self):
        super().__init__("Evidence is insufficient for the proposed verdict.")


@dataclass(frozen=True, repr=False)
class WriterAssembly:
    """Public analysis fields plus internal per-reason source attribution."""

    response: dict
    reason_source_indices: tuple[tuple[int, ...], ...]

    def __repr__(self):
        return "<WriterAssembly content redacted>"


def assemble_writer_response(
    contract, fields, *, input_type, snapshot, bound,
    evidence_is_sufficient, reason_is_supported,
    user_reports_title=None,
):
    """Use writer-owned fields only after request binding and policy checks.

    The output remains the existing AI analysis contract without a new status
    field. Backend Completed integration is separate.
    This does not establish real PII removal or semantic policy quality.
    """
    decision = assess_verdict_support(
        snapshot, bound,
        evidence_is_sufficient=evidence_is_sufficient,
        reason_is_supported=reason_is_supported,
    )
    if not decision.proposed_verdict_allowed:
        raise EvidenceInsufficient()

    citations = resolve_writer_citations(snapshot, bound)
    draft = bound.draft
    writer_fields = {
        **fields,
        "verdict": draft.verdict,
        "category": draft.category,
        "confidence": draft.confidence,
        "summary": explanation_payload(draft.summary),
        "reasons": [
            explanation_payload(reason.text) for reason in draft.reasons
        ],
    }
    response = assemble_response(
        contract, writer_fields,
        input_type=input_type,
        retrieved_evidence=citations.sources,
        selected_indices=list(range(len(citations.sources))),
        user_reports_title=user_reports_title,
    )
    return WriterAssembly(response, citations.reason_source_indices)
