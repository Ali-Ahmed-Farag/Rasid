"""Expose authenticated image analysis through HTTP."""

import asyncio

from fastapi import FastAPI, Request

from rasid_ai.errors import ServiceError
from rasid_ai.multipart_reader import read_image_upload
from rasid_ai.service_auth import require_service_key


UPLOAD_TIMEOUT_SECONDS = 5


def install_image_route(
    app: FastAPI,
    *,
    contract,
    service_key,
    executor=None,
):
    """Register image analysis with an explicit trusted executor."""

    @app.post("/v1/analyze/image")
    async def analyze_image(request: Request):
        require_service_key(
            request,
            expected_key=service_key,
        )

        try:
            async with asyncio.timeout(UPLOAD_TIMEOUT_SECONDS):
                image = await read_image_upload(request)
        except TimeoutError:
            raise ServiceError("ai_timeout") from None

        if executor is None:
            raise ServiceError("ai_unavailable")

        response = await executor(image)

        return contract.validate(
            response,
            input_type="image",
        )
