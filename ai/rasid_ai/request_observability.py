"""Propagate typed correlation IDs and content-free request metadata."""

import logging
from collections.abc import Callable
from time import perf_counter
from uuid import UUID, uuid4

from starlette.datastructures import Headers, MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from rasid_ai.errors import ERRORS, ServiceError, error_response
from rasid_ai.logging_policy import ENDPOINTS
from rasid_ai.operational_counters import RequestCounters
from rasid_ai.request_context import REQUEST_TRACE_ID


class RequestObservabilityMiddleware:
    """Observe requests without reading or retaining request bodies."""

    def __init__(
        self,
        app: ASGIApp,
        logger: logging.Logger,
        trace_id_resolver: Callable[[str | None], UUID],
        counters: RequestCounters | None = None,
    ):
        self.app = app
        self.logger = logger
        self.trace_id_resolver = trace_id_resolver
        self.counters = counters

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        trace_id = uuid4()
        state = scope.setdefault("state", {})
        state["trace_id"] = trace_id
        started = perf_counter()
        token = REQUEST_TRACE_ID.set(trace_id)

        async def send_with_trace(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Request-Id"] = str(trace_id)
            await send(message)

        try:
            values = Headers(scope=scope).getlist("X-Request-Id")
            if len(values) > 1:
                raise ServiceError("validation_error")

            try:
                resolved = self.trace_id_resolver(
                    values[0] if values else None
                )
            except (ValueError, TypeError, AttributeError):
                raise ServiceError("validation_error") from None

            if not isinstance(resolved, UUID):
                raise ServiceError("internal_error")

            trace_id = resolved
            state["trace_id"] = trace_id
            REQUEST_TRACE_ID.set(trace_id)
            await self.app(scope, receive, send_with_trace)

        except ServiceError as exception:
            response = error_response(
                Request(scope), exception.code,
                retry_after=getattr(exception, "retry_after", None),
            )
            await response(scope, receive, send_with_trace)

        except Exception as exception:
            state["error_code"] = "internal_error"
            # Uvicorn can log after this middleware resets its context.
            # Attach typed safe metadata, without copying exception content.
            try:
                exception._rasid_trace_id = trace_id
                exception._rasid_error_code = "internal_error"
            except Exception:
                pass
            raise

        finally:
            try:
                route = scope.get("route")
                endpoint = getattr(route, "path", None)
                if endpoint not in ENDPOINTS:
                    path = scope.get("path")
                    endpoint = path if path in ENDPOINTS else None

                metadata = {
                    "trace_id": trace_id,
                    "latency_ms": (perf_counter() - started) * 1000,
                }
                if endpoint in ENDPOINTS:
                    metadata["endpoint"] = endpoint

                error_code = state.get("error_code")
                if isinstance(error_code, str) and error_code in ERRORS:
                    metadata["error_code"] = error_code

                self.logger.info("request", extra=metadata)
                if self.counters is not None:
                    self.counters.record(endpoint, metadata["latency_ms"])
            finally:
                REQUEST_TRACE_ID.reset(token)
