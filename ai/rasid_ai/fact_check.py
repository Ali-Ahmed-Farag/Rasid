"""Define an internal Fact Check boundary without selecting a provider."""

import asyncio
from dataclasses import dataclass
from typing import Protocol

from rasid_ai.errors import ServiceError


@dataclass(frozen=True, repr=False)
class FactCheckReply:
    """Untrusted response text, not validated evidence or a public source."""

    text: str

    def __repr__(self):
        return "<FactCheckReply content redacted>"


class FactCheckClient(Protocol):
    """Receive a scrubbed claim after the caller's privacy gate.

    Concrete provider transport and response parsing remain unresolved.
    Returning a reply does not establish provenance, rights or claim support.
    """

    async def lookup_claim(self, *, claim: str) -> FactCheckReply:
        ...


class StubFactCheckClient:
    """Consume explicit offline replies without retaining claim arguments.

    This stub performs no network access and creates no fallback evidence.
    """

    def __init__(self, script):
        if type(script) not in (list, tuple) or any(
            not isinstance(
                item, (FactCheckReply, ServiceError, asyncio.CancelledError)
            )
            for item in script
        ):
            raise ValueError("Invalid Fact Check stub script.")
        self._script = tuple(script)
        self._position = 0

    @property
    def calls(self):
        return self._position

    def __repr__(self):
        return "<StubFactCheckClient content redacted>"

    async def lookup_claim(self, *, claim: str) -> FactCheckReply:
        if self._position >= len(self._script):
            raise ServiceError("ai_unavailable")
        item = self._script[self._position]
        self._position += 1
        if isinstance(item, BaseException):
            raise item
        return item
