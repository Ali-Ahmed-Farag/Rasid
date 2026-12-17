"""Check message-extraction JSON against the scrubbed source text."""

import json
import re

from rasid_ai.errors import ServiceError
from rasid_ai.extracted_links import normalize_links



# Conservative lexical candidates; punctuation ambiguity requires evaluation.
URL_TOKEN = re.compile(r'https?://[^\s<>"]+', re.IGNORECASE)

def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate output key.")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("Invalid JSON constant.")


def parse_message_output(raw: str, *, cleaned_text: str) -> dict:
    """Validate internal claims/links/entities without accepting phone fields.

    Exact substring checks are a conservative extraction safeguard, not a
    semantic grounding metric. Link membership here is textual; safe fetching
    still requires H-05. No verdict or source citation is produced here.
    """
    failed = False
    result = None
    try:
        if not isinstance(raw, str) or not isinstance(cleaned_text, str):
            raise ValueError("Invalid extraction input.")

        payload = json.loads(
            raw,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
        if type(payload) is not dict or set(payload) != {
            "claims", "links", "entities"
        }:
            raise ValueError("Invalid extraction fields.")

        for name, limit in (("claims", 5), ("links", 5), ("entities", 10)):
            values = payload[name]
            if type(values) is not list or len(values) > limit:
                raise ValueError("Invalid extraction list.")
            for value in values:
                if (
                    not isinstance(value, str)
                    or not value.strip()
                    or value not in cleaned_text
                ):
                    raise ValueError("Extraction is not present in source.")

        source_links = [
            match.group(0) for match in URL_TOKEN.finditer(cleaned_text)
        ]
        if any(link not in source_links for link in payload["links"]):
            raise ValueError("Link is not a complete source URL token.")

        ordered_links = sorted(
            payload["links"], key=lambda value: source_links.index(value)
        )
        result = {
            "claims": list(payload["claims"]),
            "links": normalize_links(ordered_links),
            "entities": list(payload["entities"]),
        }
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return result
