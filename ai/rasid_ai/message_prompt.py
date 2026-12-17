"""Load and render the draft message extraction prompt."""

import json
from pathlib import Path

from rasid_ai.errors import ServiceError
from rasid_ai.llm_adapter import LlmClient, ProviderReply


PROMPT_VERSION = "message-analyzer-v1"


def load_message_prompt(path: Path) -> str:
    failed = False
    prompt = None
    try:
        prompt = path.read_text(encoding="utf-8")
        if not prompt.strip():
            raise ValueError("Empty prompt.")
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return prompt


def render_message_prompt(prompt: str, cleaned_text: str) -> str:
    """Keep trusted instructions and untrusted scrubbed data in distinct keys."""
    if (
        not isinstance(prompt, str) or not prompt.strip()
        or not isinstance(cleaned_text, str)
    ):
        raise ServiceError("internal_error")
    return json.dumps(
        {"instructions": prompt, "untrusted_text": cleaned_text},
        ensure_ascii=False,
    )


class MessagePromptClient:
    """Wrap the injected client after the outer scrub gate.

    This is an internal formatting adapter, not a security boundary by itself.
    The concrete provider must account for any additional wrappers it adds.
    """

    def __init__(self, client: LlmClient, prompt: str):
        render_message_prompt(prompt, "")
        self._client = client
        self._prompt = prompt

    async def complete(
        self, *, text: str, max_output_tokens: int
    ) -> ProviderReply:
        return await self._client.complete(
            text=render_message_prompt(self._prompt, text),
            max_output_tokens=max_output_tokens,
        )
