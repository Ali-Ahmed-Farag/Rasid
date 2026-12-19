"""Assemble bounded responses from analysis fields and retrieved evidence."""

import copy

from rasid_ai.errors import ServiceError
from rasid_ai.final_agents import validate_final_agents
from rasid_ai.extracted_links import normalize_links
from rasid_ai.response_contract import ResponseContract
from rasid_ai.sources import build_sources


def assemble_response(
    contract: ResponseContract,
    fields: dict,
    *,
    input_type: str,
    retrieved_evidence: list[dict],
    selected_indices: list[int],
    user_reports_title: str | None = None,
) -> dict:
    """Build the public contract fields and validate the detached result.

    Analysis fields must come from the owning pipeline components. This
    assembler does not establish PII safety, evidence quality or explanation
    truthfulness. Long explanations are rejected for upstream rephrasing.
    """
    failed = False
    result = None
    try:
        if type(fields) is not dict:
            raise ValueError("Invalid analysis fields.")

        validate_final_agents(fields.get("agents"))
        result = {
            name: copy.deepcopy(fields[name])
            for name in (
                "verdict", "category", "confidence", "summary", "reasons",
                "extracted", "agents", "ocrText",
            )
        }
        if type(result["reasons"]) is not list:
            raise ValueError("Invalid reasons.")
        result["reasons"] = result["reasons"][:5]

        extracted = result["extracted"]
        if type(extracted) is not dict:
            raise ValueError("Invalid extracted fields.")
        result["extracted"] = {}
        for name, limit in (("claims", 5), ("phones", 5), ("entities", 10)):
            if type(extracted[name]) is not list:
                raise ValueError("Invalid extracted list.")
            result["extracted"][name] = extracted[name][:limit]
        result["extracted"]["links"] = normalize_links(extracted["links"])

        if input_type == "image":
            if not isinstance(result["ocrText"], str):
                raise ValueError("Invalid OCR text.")
            result["ocrText"] = result["ocrText"][:20000]

        result["sources"] = build_sources(
            contract, retrieved_evidence, selected_indices,
            user_reports_title=user_reports_title,
        )
        result = contract.validate(result, input_type=input_type)
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return result
