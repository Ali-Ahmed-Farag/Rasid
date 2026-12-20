"""Validate internal Fact Check candidates without defining a provider schema."""

from dataclasses import dataclass

from rasid_ai.errors import ServiceError
from rasid_ai.fact_check import FactCheckReply


@dataclass(frozen=True, repr=False)
class FactCheckCandidate:
    """Unapproved internal record produced by a trusted provider adapter.

    source_name and license carry adapter metadata, not proof of provenance
    or permission. External wire decoding and real verification remain
    provider-specific responsibilities.
    """

    text: str
    title: str
    url: str | None
    source_name: str
    license: str

    def __repr__(self):
        return "<FactCheckCandidate content redacted>"


def decode_fact_check_candidates(
    reply, *, decode_reply, contract, max_candidates,
):
    """Validate adapter output; return no approved sources or verdict.

    decode_reply is trusted application code, never model-generated code.
    Its external wire format is deliberately unspecified here.
    """
    if (
        type(reply) is not FactCheckReply
        or not isinstance(reply.text, str)
        or not callable(decode_reply)
        or type(max_candidates) is not int or max_candidates <= 0
    ):
        raise ServiceError("internal_error")

    failed = False
    result = None
    try:
        candidates = decode_reply(reply.text)
        if type(candidates) is not list or len(candidates) > max_candidates:
            raise ValueError("Invalid candidate collection.")

        checked = []
        for candidate in candidates:
            if type(candidate) is not FactCheckCandidate:
                raise ValueError("Invalid candidate record.")
            for value in (
                candidate.text, candidate.title,
                candidate.source_name, candidate.license,
            ):
                if not isinstance(value, str) or not value.strip():
                    raise ValueError("Missing candidate field.")
            descriptor = contract.validate_source({
                "type": "FactCheck",
                "title": candidate.title,
                "url": candidate.url,
            })
            checked.append(FactCheckCandidate(
                text=candidate.text,
                title=descriptor["title"],
                url=descriptor["url"],
                source_name=candidate.source_name,
                license=candidate.license,
            ))
        result = tuple(checked)
    except Exception:
        failed = True

    if failed:
        raise ServiceError("internal_error") from None
    return result
