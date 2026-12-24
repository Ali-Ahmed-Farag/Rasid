"""Read bounded JSON requests without logging their contents."""

import json

from fastapi import Request
from starlette.requests import ClientDisconnect

from rasid_ai.errors import ServiceError


MAX_JSON_BODY_BYTES = 64 * 1024


def reject_duplicate_keys(pairs):
    """Reject ambiguous JSON objects."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key.")
        result[key] = value
    return result


def reject_constant(value):
    """Reject nonstandard JSON numeric constants."""
    raise ValueError("Invalid JSON constant.")


async def read_json_request(request: Request) -> object:
    """Read a bounded UTF-8 JSON body before schema validation."""
    media_type = request.headers.get(
        "content-type", ""
    ).split(";", 1)[0].strip().lower()

    if media_type != "application/json":
        raise ServiceError("validation_error")

    lengths = request.headers.getlist("content-length")

    if lengths:
        if len(lengths) != 1:
            raise ServiceError("validation_error")

        length = lengths[0]

        if (
            not length.isascii()
            or not length.isdecimal()
            or len(length) > 10
            or int(length) > MAX_JSON_BODY_BYTES
        ):
            raise ServiceError("validation_error")

    body = bytearray()

    try:
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_JSON_BODY_BYTES:
                raise ServiceError("validation_error")
            body.extend(chunk)

        return json.loads(
            body.decode("utf-8"),
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_constant,
        )

    except (ValueError, UnicodeError, RecursionError, ClientDisconnect):
        raise ServiceError("validation_error") from None
