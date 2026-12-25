"""Expose authenticated URL analysis through the active API contract."""

import asyncio

from fastapi import FastAPI, Request

from rasid_ai.errors import ServiceError
from rasid_ai.request_body import read_json_request
from rasid_ai.request_validation import validate_link_request
from rasid_ai.service_auth import require_service_key


JSON_READ_TIMEOUT_SECONDS = 5


def install_link_route(
    app: FastAPI,
    *,
    contract,
    service_key,
    executor=None,
):
    """Register URL analysis with an explicit trusted executor."""

    @app.post("/v1/analyze/link")
    async def analyze_link(request: Request):
        require_service_key(
            request,
            expected_key=service_key,
        )

        try:
            async with asyncio.timeout(JSON_READ_TIMEOUT_SECONDS):
                payload = await read_json_request(request)
        except TimeoutError:
            raise ServiceError("ai_timeout") from None

        url = validate_link_request(payload)

        if executor is None:
            raise ServiceError("ai_unavailable")

        response = await executor(url)

        return contract.validate(
            response,
            input_type="link",
        )
