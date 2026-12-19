"""Return established errors without exposing framework exception content."""

from http import HTTPStatus
from uuid import UUID, uuid4

from rasid_ai.retry_after import clean_retry_after

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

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

FRAMEWORK_ERROR_CODES = {
    400: "validation_error",
    401: "unauthorized",
    413: "file_too_large",
    415: "unsupported_media_type",
    429: "rate_limited",
    500: "internal_error",
    503: "ai_unavailable",
    504: "ai_timeout",
}


class ServiceError(Exception):
    """Carry an established error code without request content."""

    def __init__(self, code: str):
        if code not in ERRORS:
            raise ValueError("Unsupported service error code.")
        self.code = code
        super().__init__(code)


class InvalidModelOutput(ServiceError):
    """Identify unusable model output without exposing its content."""

    def __init__(self):
        super().__init__("internal_error")


def request_trace_id(request: Request) -> UUID:
    """Reuse the middleware trace ID or generate a fallback identifier."""
    trace_id = getattr(request.state, "trace_id", None)
    if not isinstance(trace_id, UUID):
        trace_id = uuid4()
        request.state.trace_id = trace_id
    return trace_id


def error_response(
    request: Request, code: str, *, retry_after: str | None = None
) -> JSONResponse:
    """Return fixed messages without exception details or request input."""
    trace_id = request_trace_id(request)
    request.state.error_code = code
    status, message = ERRORS[code]
    response_headers = {"X-Request-Id": str(trace_id)}
    safe_retry_after = clean_retry_after(retry_after) if code == "rate_limited" else None
    if safe_retry_after is not None:
        response_headers["Retry-After"] = safe_retry_after
    return JSONResponse(
        status_code=status,
        content={
            "code": code,
            "message": message,
            "traceId": str(trace_id),
        },
        headers=response_headers,
    )


def install_error_handlers(app: FastAPI) -> None:
    """Override framework validation and sanitize HTTP exception output."""

    @app.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request, exception: RequestValidationError
    ) -> JSONResponse:
        return error_response(request, "validation_error")

    @app.exception_handler(ServiceError)
    async def controlled_error(
        request: Request, exception: ServiceError
    ) -> JSONResponse:
        return error_response(
            request, exception.code,
            retry_after=getattr(exception, "retry_after", None),
        )

    @app.exception_handler(StarletteHTTPException)
    async def framework_http_error(
        request: Request, exception: StarletteHTTPException
    ) -> JSONResponse:
        code = FRAMEWORK_ERROR_CODES.get(exception.status_code)
        if code is not None:
            return error_response(request, code)

        if exception.status_code == 422:
            # The status alone cannot distinguish image and PII failures.
            # Those established 422 responses must use ServiceError.
            return error_response(request, "internal_error")

        # Preserve other framework statuses, including routing 404/405,
        # without returning exception.detail or arbitrary headers.
        try:
            phrase = HTTPStatus(exception.status_code).phrase
        except ValueError:
            phrase = "Request failed."

        headers = {"X-Request-Id": str(request_trace_id(request))}
        if exception.status_code == 405 and exception.headers:
            allowed = exception.headers.get("Allow", "")
            methods = [method.strip() for method in allowed.split(",")]
            known_methods = {
                "GET", "HEAD", "POST", "PUT", "PATCH",
                "DELETE", "OPTIONS", "TRACE", "CONNECT",
            }
            if methods and all(method in known_methods for method in methods):
                headers["Allow"] = ", ".join(methods)

        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": phrase},
            headers=headers,
        )

    @app.exception_handler(Exception)
    async def unexpected_error(
        request: Request, exception: Exception
    ) -> JSONResponse:
        return error_response(request, "internal_error")
