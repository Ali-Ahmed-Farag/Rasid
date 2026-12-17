"""Exercise bounded HTTP exchanges with in-memory streams."""

import asyncio
import unittest
from unittest.mock import AsyncMock, Mock

from rasid_ai.fetch_addresses import FetchPolicyError
from rasid_ai.fetch_http import exchange_http
from rasid_ai.fetch_url import parse_fetch_url


class FetchHttpTests(unittest.IsolatedAsyncioTestCase):
    async def exchange(self, payload, **overrides):
        reader = asyncio.StreamReader()
        reader.feed_data(payload)
        reader.feed_eof()
        writer = Mock()
        writer.drain = AsyncMock()
        self.writer = writer
        options = dict(
            max_header_bytes=1024,
            max_body_bytes=16,
            timeout_seconds=1,
            allowed_media_types=frozenset({"text/plain"}),
        )
        options.update(overrides)
        target = parse_fetch_url(
            "https://example.com/path", allowed_ports=frozenset({443})
        )
        return await exchange_http(reader, writer, target, **options)

    async def test_bounded_response_and_original_host(self):
        result = await self.exchange(
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Content-Length: 5\r\n\r\nhello"
        )
        self.assertEqual(result.body, b"hello")
        self.assertEqual(result.status, 200)
        self.assertEqual(repr(result), "<FetchResponse content redacted>")
        sent = b"".join(call.args[0] for call in self.writer.write.call_args_list)
        self.assertIn(b"Host: example.com", sent)
        self.assertIn(b"Accept-Encoding: identity", sent)
        self.writer.close.assert_called_once()

    async def test_large_declared_or_streamed_body_is_rejected(self):
        for payload in (
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Content-Length: 100\r\n\r\n",
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Transfer-Encoding: chunked\r\n\r\n"
            b"11\r\n12345678901234567\r\n0\r\n\r\n",
        ):
            with self.subTest(payload=payload):
                with self.assertRaises(FetchPolicyError):
                    await self.exchange(payload)
                self.writer.close.assert_called_once()

    async def test_unsafe_missing_or_compressed_content_is_rejected(self):
        for headers in (
            b"Content-Type: application/octet-stream\r\n",
            b"",
            b"Content-Type: text/plain\r\nContent-Encoding: gzip\r\n",
        ):
            with self.subTest(headers=headers):
                with self.assertRaises(FetchPolicyError):
                    await self.exchange(
                        b"HTTP/1.1 200 OK\r\n" + headers
                        + b"Content-Length: 0\r\n\r\n"
                    )
                self.writer.close.assert_called_once()

    async def test_redirect_returns_headers_without_reading_body(self):
        result = await self.exchange(
            b"HTTP/1.1 302 Found\r\nLocation: /next\r\n"
            b"Content-Length: 999999\r\n\r\n"
        )
        self.assertEqual(result.status, 302)
        self.assertEqual(result.body, b"")
        self.assertIn((b"location", b"/next"), result.headers)
        self.writer.close.assert_called_once()

    async def test_truncated_response_is_rejected_and_closed(self):
        with self.assertRaises(FetchPolicyError):
            await self.exchange(
                b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
                b"Content-Length: 5\r\n\r\nhi"
            )
        self.writer.close.assert_called_once()

    async def test_oversized_headers_are_rejected(self):
        with self.assertRaises(FetchPolicyError):
            await self.exchange(
                b"HTTP/1.1 200 OK\r\nX-Large: " + b"x" * 1100
                + b"\r\nContent-Type: text/plain\r\n"
                b"Content-Length: 0\r\n\r\n"
            )
        self.writer.close.assert_called_once()



    async def test_exact_wire_header_limit_is_accepted(self):
        headers = (
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Content-Length: 2\r\n\r\n"
        )
        result = await self.exchange(
            headers + b"ok", max_header_bytes=len(headers)
        )
        self.assertEqual(result.body, b"ok")

    async def test_one_byte_over_wire_header_limit_is_rejected(self):
        headers = (
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Content-Length: 0\r\n\r\n"
        )
        with self.assertRaises(FetchPolicyError):
            await self.exchange(
                headers, max_header_bytes=len(headers) - 1
            )
        self.writer.close.assert_called_once()

    async def test_reason_phrase_counts_toward_wire_limit(self):
        payload = (
            b"HTTP/1.1 200 " + b"x" * 200
            + b"\r\nContent-Type: text/plain\r\n"
            b"Content-Length: 0\r\n\r\n"
        )
        with self.assertRaises(FetchPolicyError):
            await self.exchange(payload, max_header_bytes=128)
        self.writer.close.assert_called_once()

    async def test_header_padding_counts_toward_wire_limit(self):
        payload = (
            b"HTTP/1.1 200 OK\r\nContent-Type:"
            + b" " * 200 + b"text/plain\r\n"
            b"Content-Length: 0\r\n\r\n"
        )
        with self.assertRaises(FetchPolicyError):
            await self.exchange(payload, max_header_bytes=128)
        self.writer.close.assert_called_once()

    async def test_informational_headers_share_the_wire_budget(self):
        final_headers = (
            b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
            b"Content-Length: 0\r\n\r\n"
        )
        payload = b"HTTP/1.1 100 Continue\r\n\r\n" + final_headers
        with self.assertRaises(FetchPolicyError):
            await self.exchange(
                payload, max_header_bytes=len(final_headers)
            )
        self.writer.close.assert_called_once()



class FetchHttpLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def run_exchange(self, reader, writer):
        target = parse_fetch_url(
            "https://example.com/", allowed_ports=frozenset({443})
        )
        return await exchange_http(
            reader, writer, target,
            max_header_bytes=1024,
            max_body_bytes=16,
            timeout_seconds=0.05,
            allowed_media_types=frozenset({"text/plain"}),
        )

    def writer(self):
        writer = Mock()
        writer.drain = AsyncMock()
        return writer

    async def test_read_timeout_closes_connection(self):
        reader = asyncio.StreamReader()
        writer = self.writer()

        with self.assertRaises(FetchPolicyError):
            await self.run_exchange(reader, writer)

        writer.close.assert_called_once()

    async def test_cancellation_during_read_closes_connection(self):
        entered = asyncio.Event()

        async def blocked_read(size):
            entered.set()
            await asyncio.Event().wait()

        reader = Mock()
        reader.read = blocked_read
        writer = self.writer()
        task = asyncio.create_task(self.run_exchange(reader, writer))
        try:
            await asyncio.wait_for(entered.wait(), timeout=1)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        finally:
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

        writer.close.assert_called_once()

    async def test_write_failure_is_sanitized_and_closed(self):
        reader = asyncio.StreamReader()
        writer = self.writer()
        writer.drain.side_effect = OSError("fictional-private-sentinel")

        with self.assertRaises(FetchPolicyError) as caught:
            await self.run_exchange(reader, writer)

        self.assertEqual(
            str(caught.exception), "Fetch destination rejected."
        )
        writer.close.assert_called_once()



if __name__ == "__main__":
    unittest.main(verbosity=2)
