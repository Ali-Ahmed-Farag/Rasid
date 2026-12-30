"""Pass text analysis results between explicitly configured agent callbacks."""

import copy

from rasid_ai.errors import ServiceError
from rasid_ai.pii_gate import (
    is_trusted_shared_scrubber,
    scrub_text,
)
from rasid_ai.unicode_privacy import reject_invisible_marks
from rasid_ai.fact_researcher import FactResearchResult
from rasid_ai.link_checker import LinkAnalysis
from rasid_ai.message_analyzer import MessageAnalysis
from rasid_ai.orchestrator import run_agent_pipeline
from rasid_ai.response_contract import ResponseContract
from rasid_ai.writer_assembly import WriterAssembly


def extracted_from(previous):
    """Preserve local extraction even when message analysis reports failure."""
    outcome = previous["messageAnalyzer"]
    if outcome.value is None:
        return {
            "claims": [], "links": [], "phones": [], "entities": [],
        }
    if type(outcome.value) is not MessageAnalysis:
        raise ServiceError("internal_error")
    return copy.deepcopy(outcome.value.extracted)


async def run_text_pipeline(
    content,
    *,
    contract,
    message_agent,
    link_agent,
    research_agent,
    writer_agent,
    budget,
    timeout_seconds,
    scrubber=None,
):
    """Coordinate trusted async adapters for the text path.

    The writer adapter receives component results and proposed final statuses.
    It owns evidence conversion and response assembly. This function does not
    invent evidence, a fallback verdict or public writer-failure behavior.
    """
    if (
        not isinstance(contract, ResponseContract)
        or not isinstance(content, str) or not content.strip()
        or any(
            not callable(agent)
            for agent in (
                message_agent, link_agent, research_agent, writer_agent,
            )
        )
    ):
        raise ServiceError("internal_error")

    analysis_content = content

    if is_trusted_shared_scrubber(scrubber):
        analysis_content = scrub_text(content, scrubber)
    else:
        reject_invisible_marks(content)

    async def message(*, previous, budget, timeout_seconds):
        result = await message_agent(
            analysis_content,
            budget=budget,
            timeout_seconds=timeout_seconds,
        )
        if type(result) is not MessageAnalysis:
            raise ServiceError("internal_error")
        return result

    async def links(*, previous, budget, timeout_seconds):
        extracted = extracted_from(previous)
        result = await link_agent(
            input_url=None,
            extracted_links=extracted["links"],
            timeout_seconds=timeout_seconds,
        )
        if type(result) is not LinkAnalysis:
            raise ServiceError("internal_error")
        return result

    async def research(*, previous, budget, timeout_seconds):
        extracted = extracted_from(previous)
        result = await research_agent(
            extracted["claims"],
            timeout_seconds=timeout_seconds,
        )
        if type(result) is not FactResearchResult:
            raise ServiceError("internal_error")
        return result

    async def writer(*, previous, budget, timeout_seconds):
        agents = {
            name: outcome.status
            for name, outcome in previous.items()
        }
        agents["verdictWriter"] = "Succeeded"

        result = await writer_agent(
            analysis_content,
            extracted=extracted_from(previous),
            link_analysis=previous["linkChecker"].value,
            research=previous["factResearcher"].value,
            agents=agents,
            budget=budget,
            timeout_seconds=timeout_seconds,
        )

        if type(result) is not WriterAssembly:
            raise ServiceError("internal_error")
        response = contract.validate(result.response, input_type="text")
        if result.status not in ("Succeeded", "Skipped"):
            raise ServiceError("internal_error")

        expected_agents = {
            **agents,
            "verdictWriter": result.status,
        }

        if response["agents"] != expected_agents:
            raise ServiceError("internal_error")

        if result.status == "Skipped" and (
            response["verdict"] != "Unsure"
            or response["category"] is not None
            or response["confidence"] != 0
            or response["reasons"]
            or response["sources"]
            or result.reason_source_indices
        ):
            raise ServiceError("internal_error")

        return WriterAssembly(
            response,
            result.reason_source_indices,
            result.status,
        )

    return await run_agent_pipeline(
        {
            "messageAnalyzer": message,
            "linkChecker": links,
            "factResearcher": research,
            "verdictWriter": writer,
        },
        budget=budget,
        timeout_seconds=timeout_seconds,
    )
