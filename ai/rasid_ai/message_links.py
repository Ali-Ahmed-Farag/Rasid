"""Separate explicit HTTP(S) links from message text without network access."""

from rasid_ai.errors import ServiceError
from rasid_ai.extracted_links import normalize_links
from rasid_ai.message_output import URL_TOKEN


def redact_message_links(text: str) -> str:
    """Remove every conservative URL token, including links beyond output limits."""
    if not isinstance(text, str):
        raise ServiceError("internal_error")
    return URL_TOKEN.sub(" ", text)


def extract_message_links(text: str) -> list[str]:
    """Keep up to five normalized local links in first-appearance order.

    Full paths and queries stay local to the analysis result. They must still
    pass H-05 before fetching. Ambiguous punctuation retains the existing
    conservative URL-token behavior. Trailing RLM characters in
    message URL tokens are treated as surrounding bidi formatting.
    Internal marks remain intact for downstream rejection.
    Explicit URL inputs are not modified by this extraction rule.
    This is not general PII detection.
    """
    if not isinstance(text, str):
        raise ServiceError("internal_error")
    return normalize_links([
        match.group(0).rstrip("\u200f") for match in URL_TOKEN.finditer(text)
    ])
