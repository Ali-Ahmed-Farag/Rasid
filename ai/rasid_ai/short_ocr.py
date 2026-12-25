"""Build the established image response when OCR text is too short."""

from rasid_ai.errors import ServiceError
from rasid_ai.final_agents import AGENT_NAMES
from rasid_ai.response_contract import (
    BilingualDraftResponseContract,
    ResponseContract,
)


def short_ocr_response(
    text: str,
    *,
    contract: ResponseContract,
) -> dict | None:
    """Return the short-OCR response, or None when analysis should continue.

    Count non-whitespace Unicode code points in the full OCR result.
    This helper performs no OCR, provider calls, logging or persistence.
    """
    if not isinstance(text, str):
        raise ServiceError("image_unsupported")
    if not isinstance(contract, ResponseContract):
        raise ServiceError("internal_error")

    non_whitespace = 0
    for char in text:
        if not char.isspace():
            non_whitespace += 1
            if non_whitespace >= 5:
                return None

    summary = (
        "ما قدرناش نقرأ نص واضح في الصورة. جرّب صورة أوضح."
    )

    if isinstance(contract, BilingualDraftResponseContract):
        summary = {
            "ar": summary,
            "en": "No clear text was found in the image. Try a clearer image.",
        }

    return contract.validate(
        {
            "verdict": "Unsure",
            "category": None,
            "confidence": 0,
            "summary": summary,
            "reasons": [],
            "sources": [],
            "extracted": {
                "claims": [],
                "links": [],
                "phones": [],
                "entities": [],
            },
            "agents": dict.fromkeys(AGENT_NAMES, "Skipped"),
            "ocrText": "",
        },
        input_type="image",
    )
