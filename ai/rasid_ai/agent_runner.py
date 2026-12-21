"""Run an injected agent within a request deadline and shared budget."""

import asyncio
import math
from dataclasses import dataclass
from typing import Any

from rasid_ai.errors import InvalidModelOutput, ServiceError
from rasid_ai.token_budget import ScanTokenBudget, TokenBudgetExceeded


@dataclass(frozen=True, repr=False)
class AgentOutcome:
    """Retain an internal result without exposing content in representations."""

    status: str
    value: Any = None
    error_code: str | None = None

    def __repr__(self):
        return "<AgentOutcome content redacted>"


async def run_agent(
    operation,
    *,
    budget,
    deadline,
):
    """Invoke operation with budget and remaining timeout_seconds.

    The trusted async operation may return a component result with a final
    status, or a writer result without a status. A missing operation is skipped.
    Privacy failures, throttling, cancellation and budget exhaustion propagate.
    """
    loop = asyncio.get_running_loop()
    if (
        not isinstance(budget, ScanTokenBudget)
        or type(deadline) not in (int, float)
        or not math.isfinite(deadline)
        or (operation is not None and not callable(operation))
    ):
        raise ServiceError("internal_error")

    if operation is None:
        return AgentOutcome("Skipped")

    remaining = deadline - loop.time()
    if remaining <= 0:
        return AgentOutcome("Failed", error_code="ai_timeout")

    value = None
    error_code = None
    try:
        async with asyncio.timeout(remaining):
            value = await operation(
                budget=budget,
                timeout_seconds=remaining,
            )

        if loop.time() >= deadline:
            raise TimeoutError()

        if value is None:
            raise ValueError("Missing agent result.")

        status = getattr(value, "status", "Succeeded")
        if type(status) is not str or status not in (
            "Succeeded", "Failed", "Skipped"
        ):
            raise ValueError("Invalid final agent status.")

        code = getattr(value, "error_code", None)
        if code is not None:
            if type(code) is not str:
                raise ValueError("Invalid agent error code.")
            ServiceError(code)
        if status != "Failed" and code is not None:
            raise ValueError("Unexpected agent error code.")

        return AgentOutcome(status, value, code)

    except (asyncio.CancelledError, TokenBudgetExceeded):
        raise
    except ServiceError as error:
        if isinstance(error, InvalidModelOutput) or error.code in (
            "pii_scrub_failed", "rate_limited"
        ):
            raise
        error_code = error.code
    except TimeoutError:
        error_code = "ai_timeout"
    except Exception:
        error_code = "internal_error"

    return AgentOutcome("Failed", error_code=error_code)
