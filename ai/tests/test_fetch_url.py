"""Check URL policy offline without making DNS or HTTP requests."""

import unittest

from rasid_ai.fetch_addresses import FetchPolicyError
from rasid_ai.fetch_url import parse_fetch_url


class FetchUrlTests(unittest.TestCase):
    def parse(self, value, ports=frozenset({80, 443})):
        return parse_fetch_url(value, allowed_ports=ports)

    def test_valid_url_preserves_path_and_query_but_not_fragment(self):
        target = self.parse("https://Example.COM/path?q=fictional#fragment")
        self.assertEqual(target.scheme, "https")
        self.assertEqual(target.host, "example.com")
        self.assertEqual(target.port, 443)
        self.assertEqual(target.host_header, "example.com")
        self.assertEqual(target.request_target, "/path?q=fictional")
        self.assertEqual(repr(target), "<FetchTarget values redacted>")

    def test_public_literal_addresses_are_validated(self):
        self.assertEqual(self.parse("http://8.8.8.8").host, "8.8.8.8")
        target = self.parse("https://[2606:4700:4700::1111]/")
        self.assertEqual(target.host_header, "[2606:4700:4700::1111]")

    def test_unsafe_urls_are_rejected(self):
        values = (
            "file:///fictional", "ftp://example.com", "//example.com",
            "https:///path", "https://user:pass@example.com",
            "https://user@example.com", "http://localhost/",
            "http://LOCALHOST./", "http://a.localhost/",
            "http://metadata.google.internal/",
            "http://127.0.0.1/", "http://169.254.169.254/",
            "http://[::1]/", "http://[fe80::1%25eth0]/",
            "https://example.com:22/", "https://example.com:0/",
            "https://example.com:65536/", "https://example.com:/",
            "https://example.com\\@127.0.0.1/",
            " https://example.com/", "https://example.com/\n",
            "https://example.com/\x00", "https://exa mple.com/",
            "https://example..com/", "https://-example.com/",
            "https://example%2ecom/", "", None,
        )
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(FetchPolicyError) as caught:
                    self.parse(value)
                self.assertEqual(
                    str(caught.exception), "Fetch destination rejected."
                )

    def test_port_allowlist_is_explicit(self):
        with self.assertRaises(FetchPolicyError):
            self.parse("https://example.com", frozenset({80}))
        target = self.parse(
            "https://example.com:8443/", frozenset({8443})
        )
        self.assertEqual(target.port, 8443)
        self.assertEqual(target.host_header, "example.com:8443")

    def test_invalid_port_policy_is_rejected(self):
        for ports in (
            frozenset(), frozenset({True}), frozenset({0}),
            frozenset({65536}), frozenset({"443"}),
        ):
            with self.subTest(ports=ports):
                with self.assertRaises(FetchPolicyError):
                    self.parse("https://example.com/", ports)

    def test_dns_root_dot_is_canonicalized(self):
        self.assertEqual(
            self.parse("https://example.com./").host, "example.com"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
