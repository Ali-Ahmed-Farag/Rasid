"""Coordinate URL-only analysis without forwarding fetched page bodies."""

from rasid_ai.errors import ServiceError
from rasid_ai.unicode_privacy import reject_invisible_marks
from rasid_ai.link_checker import LinkAnalysis
from rasid_ai.link_selection import select_links
from rasid_ai.orchestrator import run_agent_pipeline
from rasid_ai.response_contract import ResponseContract
from rasid_ai.writer_assembly import WriterAssembly


async def run_link_pipeline(
    input_url,
    *,
    contract,
    link_agent,
    writer_agent,
    budget,
    timeout_seconds,
):
    """Run link checking and an explicit trusted local writer adapter.

    The adapter receives the URL locally for result assembly. It must minimize
    provider inputs and preserve the writer privacy gate. No page text,
    synthetic evidence or default verdict is produced by this coordinator.
    """
    if (
        not isinstance(contract, ResponseContract)
        or not isinstance(input_url, str) or not input_url.strip()
        or not callable(link_agent)
        or not callable(writer_agent)
    ):
        raise ServiceError("internal_error")

    reject_invisible_marks(input_url)

    selected = select_links(
        input_url=input_url,
        extracted_links=[],
    )
    if len(selected) != 1:
        raise ServiceError("internal_error")
    normalized_url = selected[0]

    async def links(*, previous, budget, timeout_seconds):
        result = await link_agent(
            input_url=normalized_url,
            extracted_links=[],
            timeout_seconds=timeout_seconds,
        )
        if type(result) is not LinkAnalysis:
            raise ServiceError("internal_error")
        return result

    async def writer(*, previous, budget, timeout_seconds):
        agents = {
            name: outcome.status
            for name, outcome in previous.items()
        }
        agents["verdictWriter"] = "Succeeded"

        result = await writer_agent(
            input_url=normalized_url,
            extracted={
                "claims": [],
                "links": [normalized_url],
                "phones": [],
                "entities": [],
            },
            link_analysis=previous["linkChecker"].value,
            agents=agents,
            budget=budget,
            timeout_seconds=timeout_seconds,
        )

        if type(result) is not WriterAssembly:
            raise ServiceError("internal_error")
        response = contract.validate(result.response, input_type="link")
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
            "messageAnalyzer": None,
            "linkChecker": links,
            "factResearcher": None,
            "verdictWriter": writer,
        },
        budget=budget,
        timeout_seconds=timeout_seconds,
    )
