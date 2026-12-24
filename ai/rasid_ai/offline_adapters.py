"""Deterministic local adapters for integration testing only."""

from rasid_ai.errors import ServiceError
from rasid_ai.link_checker import LinkAnalysis
from rasid_ai.fact_researcher import FactResearchResult
from rasid_ai.writer_assembly import WriterAssembly


def empty_extraction():
    return {
        "claims": [],
        "links": [],
        "phones": [],
        "entities": [],
    }


async def offline_message(content, *, budget, timeout_seconds):
    """Report unavailable semantic analysis without processing externally."""
    raise ServiceError("ai_unavailable")


async def offline_links(
    *, input_url, extracted_links, timeout_seconds,
):
    """Never fetch URLs or query external threat feeds."""
    if input_url is not None or extracted_links:
        return LinkAnalysis(
            "Failed", [], [], error_code="ai_unavailable"
        )

    return LinkAnalysis("Skipped", [], [])


async def offline_research(claims, *, timeout_seconds):
    """Leave semantic retrieval unavailable in integration mode."""
    if claims:
        raise ServiceError("ai_unavailable")

    return FactResearchResult("Skipped", [], [])


async def offline_writer(*args, **kwargs):
    """Return an explicit integration-only abstention."""
    return WriterAssembly(
        {
            "verdict": "Unsure",
            "category": None,
            "confidence": 0,
            "summary": (
                "وضع التكامل التجريبي فقط. "
                "التحليل الفعلي غير متاح."
            ),
            "reasons": [],
            "sources": [],
            "extracted": empty_extraction(),
            "agents": dict(kwargs["agents"]),
            "ocrText": None,
        },
        (),
    )


async def offline_bilingual_writer(*args, **kwargs):
    """Return a bilingual integration-only abstention."""
    result = await offline_writer(*args, **kwargs)

    response = {
        **result.response,
        "summary": {
            "ar": result.response["summary"],
            "en": (
                "Integration testing mode only. "
                "Actual analysis is unavailable."
            ),
        },
    }

    return WriterAssembly(response, ())
