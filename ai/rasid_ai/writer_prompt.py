"""Load and render the registered draft verdict writer prompt."""

import json
from pathlib import Path

from rasid_ai.errors import ServiceError
from rasid_ai.prompt_registry import verify_prompt_registry
from rasid_ai.writer_evidence import WriterEvidenceSnapshot


PROMPT_VERSION = "verdict-writer-v1"
BILINGUAL_DRAFT_PROMPT_VERSION = "verdict-writer-v2-bilingual-draft"


def load_writer_prompt(path: Path) -> str:
    """Load the existing single-language writer prompt."""
    return _load_registered_writer_prompt(
        path,
        version=PROMPT_VERSION,
        relative="verdict-writer/v1.txt",
    )


def load_bilingual_writer_prompt(path: Path) -> str:
    """Load the explicit inactive bilingual draft prompt."""
    return _load_registered_writer_prompt(
        path,
        version=BILINGUAL_DRAFT_PROMPT_VERSION,
        relative="verdict-writer/v2-bilingual-draft.txt",
    )


def _load_registered_writer_prompt(path, *, version, relative):
    """Verify the selected prompt identity and registered content."""
    failed = False
    prompt = None
    try:
        root = path.parent.parent
        expected = root / relative
        if path.resolve(strict=True) != expected.resolve(strict=True):
            raise ValueError("Unexpected writer prompt path.")
        prompt = verify_prompt_registry(root)[version]
        registry = json.loads(
            (root / "registry.json").read_text(encoding="utf-8")
        )
        entries = [
            entry for entry in registry["prompts"]
            if entry["version"] == version
        ]
        if (
            len(entries) != 1
            or entries[0]["path"] != relative
            or prompt != expected.read_text(encoding="utf-8")
        ):
            raise ValueError("Unexpected writer prompt registration.")
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return prompt


def render_writer_prompt(
    prompt: str,
    snapshot: WriterEvidenceSnapshot,
    *,
    cleaned_text: str,
) -> str:
    """Render trusted instructions and scrubbed request-local data."""
    if (
        not isinstance(prompt, str) or not prompt.strip()
        or type(snapshot) is not WriterEvidenceSnapshot
        or not isinstance(cleaned_text, str)
    ):
        raise ServiceError("internal_error")

    return json.dumps(
        {
            "instructions": prompt,
            "untrusted_text": cleaned_text,
            "untrusted_evidence": snapshot.prompt_evidence(),
        },
        ensure_ascii=False,
        allow_nan=False,
    )


class WriterPromptClient:
    """Render the same request-local snapshot for each provider attempt."""

    def __init__(self, client, prompt, snapshot):
        render_writer_prompt(prompt, snapshot, cleaned_text="")
        self._client = client
        self._prompt = prompt
        self._snapshot = snapshot

    def render(self, cleaned_text: str) -> str:
        return render_writer_prompt(
            self._prompt,
            self._snapshot,
            cleaned_text=cleaned_text,
        )

    async def complete(self, *, text: str, max_output_tokens: int):
        return await self._client.complete(
            text=self.render(text),
            max_output_tokens=max_output_tokens,
        )
