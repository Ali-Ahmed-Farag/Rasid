"""Apply existing privacy controls at the verdict writer boundary."""

from rasid_ai.errors import InvalidModelOutput
from rasid_ai.message_links import redact_message_links
from rasid_ai.pii_gate import scrub_text


def clean_writer_input(text, scrubber):
    """Scrub private values and redact recognized embedded links."""
    cleaned = scrub_text(text, scrubber)
    return redact_message_links(cleaned)


def validate_writer_output(bound, scrubber):
    """Reject detected private output rather than rewriting explanations."""
    texts = (
        bound.draft.summary,
        *(reason.text for reason in bound.draft.reasons),
    )

    for text in texts:
        cleaned = clean_writer_input(text, scrubber)
        if cleaned != text:
            raise InvalidModelOutput()
