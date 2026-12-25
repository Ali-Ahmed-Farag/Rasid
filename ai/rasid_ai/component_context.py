"""Bind aggregate counters to an isolated execution context."""

from contextlib import contextmanager
from contextvars import ContextVar


_current_counters = ContextVar(
    "rasid_component_counters",
    default=None,
)


def current_component_counters():
    return _current_counters.get()


@contextmanager
def bind_component_counters(counters):
    token = _current_counters.set(counters)
    try:
        yield
    finally:
        _current_counters.reset(token)


class ComponentCountersMiddleware:
    """Bind application counters for the lifetime of an HTTP request."""

    def __init__(self, app, *, counters):
        self.app = app
        self.counters = counters

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        with bind_component_counters(self.counters):
            await self.app(scope, receive, send)
