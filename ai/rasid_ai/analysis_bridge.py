"""Bridge internal pipeline outcomes to validated HTTP responses."""

from rasid_ai.errors import ServiceError
from rasid_ai.orchestrator import PipelineResult
from rasid_ai.writer_assembly import WriterAssembly


def extract_pipeline_response(
    result, *, contract, input_type,
):
    """Return a validated writer response without inventing fallbacks."""
    if type(result) is not PipelineResult:
        raise ServiceError("internal_error")

    outcomes = dict(result.outcomes)
    writer = outcomes.get("verdictWriter")

    if writer is None:
        raise ServiceError("internal_error")

    if writer.status != "Succeeded":
        code = writer.error_code

        if code in (
            "ai_timeout",
            "ai_unavailable",
            "pii_scrub_failed",
            "rate_limited",
        ):
            raise ServiceError(code)

        raise ServiceError("internal_error")

    if type(writer.value) is not WriterAssembly:
        raise ServiceError("internal_error")

    response = contract.validate(
        writer.value.response,
        input_type=input_type,
    )

    if response["agents"] != result.agents:
        raise ServiceError("internal_error")

    return response
