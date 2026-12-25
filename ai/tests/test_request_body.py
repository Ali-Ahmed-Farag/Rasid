"""Verify bounded JSON reading and malformed request rejection."""

import json
import unittest

from starlette.requests import Request

from rasid_ai.errors import ServiceError
from rasid_ai.request_body import (
    MAX_JSON_BODY_BYTES,
    read_json_request,
)


def make_request(chunks, headers=None):
    messages = iter([
        {
            "type": "http.request",
            "body": chunk,
            "more_body": index < len(chunks) - 1,
        }
        for index, chunk in enumerate(chunks)
    ])

    async def receive():
        return next(messages, {"type": "http.disconnect"})

    return Request({
        "type": "http",
        "method": "POST",
        "path": "/v1/analyze/text",
        "headers": headers if headers is not None else [
            (b"content-type", b"application/json"),
        ],
    }, receive)


class RequestBodyTests(unittest.IsolatedAsyncioTestCase):

    async def assert_invalid(self, request):
        with self.assertRaises(ServiceError) as caught:
            await read_json_request(request)
        self.assertEqual(caught.exception.code, "validation_error")

    async def test_multilingual_json(self):
        payload = {"content": "Hello مرحبا 😀"}
        body = json.dumps(payload, ensure_ascii=False).encode()
        result = await read_json_request(make_request([body]))
        self.assertEqual(result, payload)

    async def test_multiple_chunks(self):
        request = make_request([b'{"content":', b'"hello"}'])
        self.assertEqual(
            await read_json_request(request),
            {"content": "hello"},
        )

    async def test_invalid_json(self):
        for body in (b"", b"{", b'{"content":}'):
            await self.assert_invalid(make_request([body]))

    async def test_invalid_utf8(self):
        await self.assert_invalid(make_request([b"\xff"]))

    async def test_duplicate_keys(self):
        await self.assert_invalid(make_request([
            b'{"content":"first","content":"second"}'
        ]))

    async def test_nonstandard_constants(self):
        for value in (b"NaN", b"Infinity", b"-Infinity"):
            await self.assert_invalid(make_request([value]))

    async def test_wrong_media_type(self):
        await self.assert_invalid(make_request(
            [b"{}"],
            [(b"content-type", b"text/plain")],
        ))

    async def test_missing_media_type(self):
        await self.assert_invalid(make_request([b"{}"], []))

    async def test_exact_body_limit(self):
        body = b"{}" + b" " * (MAX_JSON_BODY_BYTES - 2)
        self.assertEqual(
            await read_json_request(make_request([body])),
            {},
        )

    async def test_oversized_body(self):
        await self.assert_invalid(make_request([
            b"x" * (MAX_JSON_BODY_BYTES + 1)
        ]))

    async def test_oversized_stream(self):
        await self.assert_invalid(make_request([
            b"x" * MAX_JSON_BODY_BYTES,
            b"x",
        ]))

    async def test_invalid_content_length(self):
        for value in (
            b"-1", b"abc", b"", b"65537", b"99999999999"
        ):
            await self.assert_invalid(make_request(
                [b"{}"],
                [
                    (b"content-type", b"application/json"),
                    (b"content-length", value),
                ],
            ))

    async def test_duplicate_content_length(self):
        await self.assert_invalid(make_request(
            [b"{}"],
            [
                (b"content-type", b"application/json"),
                (b"content-length", b"2"),
                (b"content-length", b"2"),
            ],
        ))


if __name__ == "__main__":
    unittest.main(verbosity=2)
