"""Coordinate injected agents using request-local outcomes and resources."""

import asyncio
import math
from time import perf_counter
from dataclasses import dataclass
from types import MappingProxyType

from rasid_ai.agent_runner import run_agent
from rasid_ai.component_context import current_component_counters
from rasid_ai.errors import ServiceError
from rasid_ai.final_agents import validate_final_agents
from rasid_ai.token_budget import ScanTokenBudget


AGENT_ORDER = (
    "messageAnalyzer",
    "linkChecker",
    "factResearcher",
    "verdictWriter",
)


@dataclass(frozen=True, repr=False)
class PipelineResult:
    """Internal outcomes without selecting a public failure fallback."""

    outcomes: tuple

    @property
    def agents(self):
        return {
            name: outcome.status
            for name, outcome in self.outcomes
        }

    def __repr__(self):
        return "<PipelineResult content redacted>"


async def run_agent_pipeline(
    operations,
    *,
    budget,
    timeout_seconds,
):
    """Run trusted async callbacks in the explicit offline stage order.

    Each callback receives previous outcomes, the shared budget and remaining
    timeout_seconds. None skips a stage. Ordinary failures remain available
    to later stages. Fatal errors retain run_agent propagation.
    """
    if (
        type(operations) is not dict
        or set(operations) != set(AGENT_ORDER)
        or any(
            operation is not None and not callable(operation)
            for operation in operations.values()
        )
        or not isinstance(budget, ScanTokenBudget)
        or type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
    ):
        raise ServiceError("internal_error")

    selected = dict(operations)
    deadline = asyncio.get_running_loop().time() + timeout_seconds
    outcomes = {}

    for name in AGENT_ORDER:
        operation = selected[name]
        invoke = None

        if operation is not None:
            previous = MappingProxyType(dict(outcomes))

            async def invoke(
                *, budget, timeout_seconds,
                operation=operation, previous=previous,
            ):
                return await operation(
                    previous=previous,
                    budget=budget,
                    timeout_seconds=timeout_seconds,
                )

        counters = current_component_counters()
        started = perf_counter()
        status = "Failed"

        try:
            outcomes[name] = await run_agent(
                invoke,
                budget=budget,
                deadline=deadline,
            )
            status = outcomes[name].status
        finally:
            if counters is not None:
                counters.record_agent(
                    name,
                    status,
                    (perf_counter() - started) * 1000,
                )

    result = PipelineResult(tuple(outcomes.items()))
    validate_final_agents(result.agents)
    return result
