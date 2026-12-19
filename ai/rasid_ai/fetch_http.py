"""Exchange one bounded HTTP response over an already pinned connection."""

import asyncio
import math
from dataclasses import dataclass
from urllib.parse import quote

import h11

from rasid_ai.fetch_addresses import (
    FetchPolicyError, FetchResponseRejected, FetchTransportError, FetchTimeoutError,
)
from rasid_ai.fetch_url import FetchTarget


REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})


@dataclass(frozen=True, repr=False)
class FetchResponse:
    """Keep fetched content out of automatic representations."""

    status: int
    headers: tuple[tuple[bytes, bytes], ...]
    body: bytes
    redirect_count: int = 0

    def __repr__(self) -> str:
        return "<FetchResponse content redacted>"


async def exchange_http(
    reader,
    writer,
    target: FetchTarget,
    *,
    max_header_bytes: int,
    max_body_bytes: int,
    timeout_seconds: float,
    allowed_media_types: frozenset[str],
) -> FetchResponse:
    """Send one GET, bound the entire exchange and always close the stream.

    Redirect responses return headers only for a separate policy check.
    Compression is refused rather than decoded without a decoded-size bound.
    No cookies, credentials or caller-supplied headers are forwarded.
    """
    try:
        if (
            any(type(value) is not int or value <= 0
                for value in (max_header_bytes, max_body_bytes))
            or isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not math.isfinite(timeout_seconds)
            or timeout_seconds <= 0
            or not allowed_media_types
        ):
            raise FetchPolicyError()

        connection = h11.Connection(
            h11.CLIENT, max_incomplete_event_size=max_header_bytes
        )
        # Preserve existing percent escapes while encoding Unicode path/query.
        request_target = quote(
            target.request_target,
            safe="/?:@!$&'()*+,;=-._~%",
        ).encode("ascii")
        request = h11.Request(
            method=b"GET",
            target=request_target,
            headers=[
                (b"Host", target.host_header.encode("ascii")),
                (b"Connection", b"close"),
                (b"Accept-Encoding", b"identity"),
            ],
        )

        async with asyncio.timeout(timeout_seconds):
            writer.write(connection.send(request))
            writer.write(connection.send(h11.EndOfMessage()))
            await writer.drain()

            response = None
            body = bytearray()
            header_total = 0

            while True:
                event = connection.next_event()
                if event is h11.NEED_DATA:
                    # Count actual wire bytes until the final response headers.
                    # A one-byte header read cannot consume body bytes early.
                    data = await reader.read(1 if response is None else 4096)
                    if response is None:
                        header_total += len(data)
                        if header_total > max_header_bytes:
                            raise FetchResponseRejected()
                    connection.receive_data(data)
                    continue

                if isinstance(event, (h11.InformationalResponse, h11.Response)):
                    if isinstance(event, h11.InformationalResponse):
                        if event.status_code == 101:
                            raise FetchResponseRejected()
                        continue

                    response = event
                    headers = tuple(event.headers)
                    if event.status_code in REDIRECT_STATUSES:
                        return FetchResponse(event.status_code, headers, b"")

                    media_values = [
                        value for name, value in headers
                        if name == b"content-type"
                    ]
                    if len(media_values) != 1:
                        raise FetchResponseRejected()
                    media = media_values[0].split(b";", 1)[0].strip()
                    if media.decode("ascii").lower() not in allowed_media_types:
                        raise FetchResponseRejected()

                    for name, value in headers:
                        if name == b"content-encoding" and value.lower() != b"identity":
                            raise FetchResponseRejected()
                        if name == b"content-length" and int(value) > max_body_bytes:
                            raise FetchResponseRejected()

                elif isinstance(event, h11.Data):
                    if response is None or len(body) + len(event.data) > max_body_bytes:
                        raise FetchResponseRejected()
                    body.extend(event.data)

                elif isinstance(event, h11.EndOfMessage):
                    if response is None:
                        raise FetchResponseRejected()
                    if event.headers:
                        # Trailers are not consumed by this baseline.
                        raise FetchResponseRejected()
                    return FetchResponse(
                        response.status_code, tuple(response.headers), bytes(body)
                    )

                else:
                    raise FetchResponseRejected()

    except asyncio.CancelledError:
        raise
    except FetchPolicyError:
        raise
    except (h11.RemoteProtocolError, UnicodeDecodeError):
        raise FetchResponseRejected() from None
    except TimeoutError:
        raise FetchTimeoutError() from None
    except Exception:
        raise FetchTransportError() from None
    finally:
        writer.close()
