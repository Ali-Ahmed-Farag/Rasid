"""Expose authenticated text analysis through the active API contract."""

import asyncio

from fastapi import FastAPI, Request

from rasid_ai.errors import ServiceError
from rasid_ai.request_body import read_json_request
from rasid_ai.request_validation import validate_text_request
from rasid_ai.service_auth import require_service_key


JSON_READ_TIMEOUT_SECONDS = 5


def install_text_route(
    app: FastAPI,
    *,
    contract,
    service_key,
    executor=None,
):
    """Register the text endpoint with an explicit analysis executor."""

    @app.post("/v1/analyze/text")
    async def analyze_text(request: Request):
        require_service_key(
            request,
            expected_key=service_key,
        )

        try:
            async with asyncio.timeout(JSON_READ_TIMEOUT_SECONDS):
                payload = await read_json_request(request)
        except TimeoutError:
            raise ServiceError("ai_timeout") from None

        content = validate_text_request(payload)

        if executor is None:
            raise ServiceError("ai_unavailable")

        response = await executor(content)

        return contract.validate(
            response,
            input_type="text",
        )
