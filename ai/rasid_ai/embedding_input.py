"""Bound local embedding input before tokenization."""

MAX_INPUT_CHARACTERS = 16_384
MAX_INPUT_BYTES = 65_536


def validate_embedding_input(text: str) -> None:
    """Reject invalid or oversized multilingual input."""

    if type(text) is not str:
        raise ValueError("Invalid embedding input.")

    if len(text) > MAX_INPUT_CHARACTERS:
        raise ValueError("Embedding input exceeds character limit.")

    if not text.strip():
        raise ValueError("Invalid embedding input.")

    if len(text.encode("utf-8")) > MAX_INPUT_BYTES:
        raise ValueError("Embedding input exceeds byte limit.")
