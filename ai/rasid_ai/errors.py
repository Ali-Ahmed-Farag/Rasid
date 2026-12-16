"""Return established error envelopes without exposing exception content."""

from uuid import UUID, uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

ERRORS = {
    "validation_error": (400, "Invalid input."),
    "unauthorized": (401, "Service authentication failed."),
    "file_too_large": (413, "Uploaded file is too large."),
    "unsupported_media_type": (415, "Unsupported media type."),
    "image_unsupported": (422, "The image could not be processed."),
    "pii_scrub_failed": (422, "Privacy filtering could not be completed."),
    "rate_limited": (429, "The service is temporarily rate limited."),
    "internal_error": (500, "The analysis could not be completed."),
    "ai_unavailable": (503, "The analysis service is unavailable."),
    "ai_timeout": (504, "The analysis timed out."),
}


class ServiceError(Exception):
    """Carry an established error code without request content."""

    def __init__(self, code: str):
        if code not in ERRORS:
            raise ValueError("Unsupported service error code.")
        self.code = code
        super().__init__(code)


def error_response(request: Request, code: str) -> JSONResponse:
    """Use the request trace ID and a fixed non-content error message."""
    trace_id = getattr(request.state, "trace_id", None)
    if not isinstance(trace_id, UUID):
        trace_id = uuid4()
        request.state.trace_id = trace_id

    status, message = ERRORS[code]
    return JSONResponse(
        status_code=status,
        content={
            "code": code,
            "message": message,
            "traceId": str(trace_id),
        },
        headers={"X-Request-Id": str(trace_id)},
    )


def install_error_handlers(app: FastAPI) -> None:
    """Install controlled and unexpected error envelope handlers."""

    @app.exception_handler(ServiceError)
    async def controlled_error(
        request: Request, exception: ServiceError
    ) -> JSONResponse:
        return error_response(request, exception.code)

    @app.exception_handler(Exception)
    async def unexpected_error(
        request: Request, exception: Exception
    ) -> JSONResponse:
        return error_response(request, "internal_error")
