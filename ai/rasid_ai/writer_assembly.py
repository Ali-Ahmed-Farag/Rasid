"""Assemble policy-checked writer fields with request-bound citations."""

from dataclasses import dataclass, replace

from rasid_ai.response_assembler import assemble_response
from rasid_ai.verdict_output import BilingualText, explanation_payload
from rasid_ai.verdict_policy import assess_verdict_support
from rasid_ai.writer_evidence import resolve_writer_citations


class EvidenceInsufficient(Exception):
    """Legacy internal exception retained for import compatibility."""


INSUFFICIENT_SUMMARY_AR = (
    "الأدلة المتاحة غير كافية لإصدار حكم موثوق."
)

INSUFFICIENT_SUMMARY_EN = (
    "The available evidence is insufficient for a reliable verdict."
)

FILTERED_SUMMARY_AR = (
    "تم التقييم بناءً على الأدلة المتاحة التي اجتازت التحقق."
)

FILTERED_SUMMARY_EN = (
    "The assessment uses the available evidence that passed validation."
)


def _trusted_summary(summary, *, insufficient):
    """Return fixed wording without provider-generated claims."""
    if insufficient:
        ar = INSUFFICIENT_SUMMARY_AR
        en = INSUFFICIENT_SUMMARY_EN
    else:
        ar = FILTERED_SUMMARY_AR
        en = FILTERED_SUMMARY_EN

    if isinstance(summary, BilingualText):
        return {"ar": ar, "en": en}

    return ar


@dataclass(frozen=True, repr=False)
class WriterAssembly:
    """Public analysis fields plus internal per-reason source attribution."""

    response: dict
    reason_source_indices: tuple[tuple[int, ...], ...]
    status: str = "Succeeded"

    def __repr__(self):
        return "<WriterAssembly content redacted>"


def assemble_skipped_writer_response(
    contract, fields, *, input_type, bilingual,
):
    """Return local abstention without invoking the writer provider."""
    from rasid_ai.errors import ServiceError

    if (
        type(fields) is not dict
        or type(fields.get("agents")) is not dict
        or "verdictWriter" not in fields["agents"]
    ):
        raise ServiceError("internal_error")

    summary = INSUFFICIENT_SUMMARY_AR

    if bilingual:
        summary = {
            "ar": INSUFFICIENT_SUMMARY_AR,
            "en": INSUFFICIENT_SUMMARY_EN,
        }

    response = assemble_response(
        contract,
        {
            **fields,
            "agents": {
                **fields["agents"],
                "verdictWriter": "Skipped",
            },
            "verdict": "Unsure",
            "category": None,
            "confidence": 0,
            "summary": summary,
            "reasons": [],
        },
        input_type=input_type,
        retrieved_evidence=[],
        selected_indices=[],
    )

    return WriterAssembly(
        response=response,
        reason_source_indices=(),
        status="Skipped",
    )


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
    draft = bound.draft

    retained = tuple(
        draft.reasons[index]
        for index in decision.retained_reason_indices
    )

    removed = len(retained) != len(draft.reasons)

    abstain = (
        draft.verdict == "Unsure"
        or not decision.evidence_sufficient
        or not retained
    )

    if abstain:
        retained = ()

    filtered_draft = replace(draft, reasons=retained)
    filtered_bound = replace(bound, draft=filtered_draft)

    citations = resolve_writer_citations(
        snapshot, filtered_bound
    )

    if abstain or removed:
        summary = _trusted_summary(
            draft.summary, insufficient=abstain
        )
    else:
        summary = explanation_payload(draft.summary)

    from rasid_ai.errors import ServiceError

    if (
        type(fields) is not dict
        or type(fields.get("agents")) is not dict
        or "verdictWriter" not in fields["agents"]
    ):
        raise ServiceError("internal_error")

    writer_fields = {
        **fields,
        "agents": {
            **fields["agents"],
            "verdictWriter": "Succeeded",
        },
        "verdict": "Unsure" if abstain else draft.verdict,
        "category": None if abstain else draft.category,
        "confidence": 0 if abstain else draft.confidence,
        "summary": summary,
        "reasons": [
            explanation_payload(reason.text)
            for reason in retained
        ],
    }

    response = assemble_response(
        contract,
        writer_fields,
        input_type=input_type,
        retrieved_evidence=citations.sources,
        selected_indices=list(range(len(citations.sources))),
        user_reports_title=user_reports_title,
    )

    return WriterAssembly(
        response, citations.reason_source_indices
    )
