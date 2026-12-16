"""Propagate request IDs and log content-free request metadata."""

import logging
from collections.abc import Callable
from time import perf_counter
from uuid import UUID

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from rasid_ai.logging_policy import ENDPOINTS
from rasid_ai.operational_counters import RequestCounters


class RequestObservabilityMiddleware:
    """Observe HTTP requests without reading bodies or logging raw paths.

    The caller supplies the request-ID policy. Invalid-header behavior is
    intentionally not selected here while the contract review is pending.
    """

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

        raw_id = Headers(scope=scope).get("X-Request-Id")
        trace_id = self.trace_id_resolver(raw_id)
        if not isinstance(trace_id, UUID):
            raise TypeError("Request-ID resolver must return a UUID.")

        scope.setdefault("state", {})["trace_id"] = trace_id
        started = perf_counter()

        async def send_with_trace(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Request-Id"] = str(trace_id)
            await send(message)

        try:
            await self.app(scope, receive, send_with_trace)
        finally:
            route = scope.get("route")
            endpoint = getattr(route, "path", None)
            metadata = {
                "trace_id": trace_id,
                "latency_ms": (perf_counter() - started) * 1000,
            }
            if endpoint in ENDPOINTS:
                metadata["endpoint"] = endpoint
            self.logger.info("request", extra=metadata)
            if self.counters is not None:
                self.counters.record(endpoint, metadata["latency_ms"])
