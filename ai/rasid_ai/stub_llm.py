"""Provide scripted offline replies without retaining request text."""

from collections import deque

from rasid_ai.llm_adapter import ProviderReply, ProviderUnavailable


class StubLlmClient:
    """Use fictional scripted results for tests; never contact a provider."""

    def __init__(self, steps: list[ProviderReply | Exception]):
        if type(steps) is not list or any(
            not isinstance(step, (ProviderReply, Exception)) for step in steps
        ):
            raise ValueError("Invalid offline provider script.")
        self._steps = deque(steps)
        self.call_count = 0

    def __repr__(self):
        return "<StubLlmClient offline>"

    async def complete(
        self, *, text: str, max_output_tokens: int
    ) -> ProviderReply:
        """Consume one scripted result, storing neither text nor credentials."""
        self.call_count += 1
        if not self._steps:
            raise ProviderUnavailable()
        step = self._steps.popleft()
        if isinstance(step, Exception):
            raise step
        return step
