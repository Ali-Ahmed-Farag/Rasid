"""Verify pinned connection behavior without opening real sockets."""

import asyncio
import unittest
from unittest.mock import AsyncMock, Mock, patch

from rasid_ai.fetch_addresses import FetchPolicyError
from rasid_ai.fetch_connection import open_pinned_connection, verify_peer
from rasid_ai.fetch_url import parse_fetch_url


class FetchConnectionTests(unittest.IsolatedAsyncioTestCase):
    def target(self, scheme="https"):
        return parse_fetch_url(
            scheme + "://example.com/", allowed_ports=frozenset({80, 443})
        )

    def fixtures(self, peer="8.8.8.8"):
        raw = Mock()
        raw.getpeername.return_value = (peer, 443)
        writer = Mock()
        writer.get_extra_info.return_value = (peer, 443)
        reader = Mock()
        return raw, reader, writer

    async def test_https_pins_ip_and_uses_original_tls_hostname(self):
        raw, reader, writer = self.fixtures()
        connect = AsyncMock()
        streams = AsyncMock(return_value=(reader, writer))
        loop = asyncio.get_running_loop()
        with patch("rasid_ai.fetch_connection._create_socket", return_value=raw),              patch.object(loop, "sock_connect", connect),              patch("rasid_ai.fetch_connection.asyncio.open_connection", streams):
            result = await open_pinned_connection(
                self.target(), "8.8.8.8", timeout_seconds=1
            )

        self.assertEqual(result, (reader, writer))
        connect.assert_awaited_once_with(raw, ("8.8.8.8", 443))
        options = streams.call_args.kwargs
        self.assertEqual(options["server_hostname"], "example.com")
        self.assertTrue(options["ssl"].check_hostname)
        self.assertEqual(options["ssl"].verify_mode, 2)
        self.assertIs(options["sock"], raw)
        raw.close.assert_not_called()

    async def test_peer_mismatch_closes_socket_before_tls(self):
        raw, reader, writer = self.fixtures(peer="1.1.1.1")
        streams = AsyncMock()
        with patch("rasid_ai.fetch_connection._create_socket", return_value=raw),              patch.object(asyncio.get_running_loop(), "sock_connect", AsyncMock()),              patch("rasid_ai.fetch_connection.asyncio.open_connection", streams):
            with self.assertRaises(FetchPolicyError):
                await open_pinned_connection(
                    self.target(), "8.8.8.8", timeout_seconds=1
                )
        streams.assert_not_called()
        raw.close.assert_called_once()

    async def test_private_destination_never_creates_socket(self):
        with patch("rasid_ai.fetch_connection._create_socket") as factory:
            with self.assertRaises(FetchPolicyError):
                await open_pinned_connection(
                    self.target(), "127.0.0.1", timeout_seconds=1
                )
        factory.assert_not_called()

    async def test_cancellation_closes_socket(self):
        raw, reader, writer = self.fixtures()
        with patch("rasid_ai.fetch_connection._create_socket", return_value=raw),              patch.object(
                 asyncio.get_running_loop(), "sock_connect",
                 AsyncMock(side_effect=asyncio.CancelledError()),
             ):
            with self.assertRaises(asyncio.CancelledError):
                await open_pinned_connection(
                    self.target(), "8.8.8.8", timeout_seconds=1
                )
        raw.close.assert_called_once()

    async def test_http_does_not_enable_tls(self):
        raw, reader, writer = self.fixtures()
        streams = AsyncMock(return_value=(reader, writer))
        with patch("rasid_ai.fetch_connection._create_socket", return_value=raw),              patch.object(asyncio.get_running_loop(), "sock_connect", AsyncMock()),              patch("rasid_ai.fetch_connection.asyncio.open_connection", streams):
            await open_pinned_connection(
                self.target("http"), "8.8.8.8", timeout_seconds=1
            )
        self.assertEqual(streams.call_args.kwargs, {"sock": raw})

    async def test_missing_or_nonpublic_peer_is_rejected(self):
        for peer in (None, (), ("127.0.0.1", 443), ("1.1.1.1", 443)):
            with self.subTest(peer=peer):
                with self.assertRaises(FetchPolicyError):
                    verify_peer(peer, "8.8.8.8")


    async def test_tls_failure_closes_socket(self):
        raw, reader, writer = self.fixtures()
        with patch("rasid_ai.fetch_connection._create_socket", return_value=raw), \
             patch.object(asyncio.get_running_loop(), "sock_connect", AsyncMock()), \
             patch(
                 "rasid_ai.fetch_connection.asyncio.open_connection",
                 AsyncMock(side_effect=OSError("fictional-tls-sentinel")),
             ):
            with self.assertRaises(FetchPolicyError) as caught:
                await open_pinned_connection(
                    self.target(), "8.8.8.8", timeout_seconds=1
                )
        raw.close.assert_called_once()
        self.assertEqual(
            str(caught.exception), "Fetch destination rejected."
        )

    async def test_peer_mismatch_after_tls_closes_writer(self):
        raw, reader, writer = self.fixtures()
        writer.get_extra_info.return_value = ("1.1.1.1", 443)
        with patch("rasid_ai.fetch_connection._create_socket", return_value=raw), \
             patch.object(asyncio.get_running_loop(), "sock_connect", AsyncMock()), \
             patch(
                 "rasid_ai.fetch_connection.asyncio.open_connection",
                 AsyncMock(return_value=(reader, writer)),
             ):
            with self.assertRaises(FetchPolicyError):
                await open_pinned_connection(
                    self.target(), "8.8.8.8", timeout_seconds=1
                )
        writer.close.assert_called_once()

    async def test_connect_timeout_closes_socket(self):
        raw, reader, writer = self.fixtures()

        async def blocked_connect(*args, **kwargs):
            await asyncio.Event().wait()

        with patch("rasid_ai.fetch_connection._create_socket", return_value=raw), \
             patch.object(
                 asyncio.get_running_loop(), "sock_connect", blocked_connect
             ):
            with self.assertRaises(FetchPolicyError):
                await open_pinned_connection(
                    self.target(), "8.8.8.8", timeout_seconds=0.01
                )
        raw.close.assert_called_once()

    async def test_invalid_timeouts_never_create_socket(self):
        with patch("rasid_ai.fetch_connection._create_socket") as factory:
            for timeout in (0, -1, True, None, float("inf"), float("nan")):
                with self.subTest(timeout=timeout):
                    with self.assertRaises(FetchPolicyError):
                        await open_pinned_connection(
                            self.target(), "8.8.8.8",
                            timeout_seconds=timeout,
                        )
        factory.assert_not_called()

    async def test_cancellation_during_tls_closes_socket(self):
        raw, reader, writer = self.fixtures()
        with patch("rasid_ai.fetch_connection._create_socket", return_value=raw), \
             patch.object(asyncio.get_running_loop(), "sock_connect", AsyncMock()), \
             patch(
                 "rasid_ai.fetch_connection.asyncio.open_connection",
                 AsyncMock(side_effect=asyncio.CancelledError()),
             ):
            with self.assertRaises(asyncio.CancelledError):
                await open_pinned_connection(
                    self.target(), "8.8.8.8", timeout_seconds=1
                )
        raw.close.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
