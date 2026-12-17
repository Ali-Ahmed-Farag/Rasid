"""Exercise address policy with offline fixtures only."""

import unittest

from rasid_ai.fetch_addresses import (
    FetchPolicyError,
    public_address,
    validate_addresses,
)


class FetchAddressTests(unittest.TestCase):
    def test_public_ipv4_and_ipv6_are_accepted(self):
        self.assertEqual(str(public_address("8.8.8.8")), "8.8.8.8")
        self.assertEqual(
            str(public_address("2606:4700:4700::1111")),
            "2606:4700:4700::1111",
        )

    def test_nonpublic_and_special_addresses_are_rejected(self):
        fixtures = (
            "127.0.0.1", "0.0.0.0", "10.0.0.1", "172.17.0.1",
            "192.168.1.1", "100.64.0.1", "169.254.169.254",
            "192.0.2.1", "198.51.100.1", "203.0.113.1",
            "224.0.0.1", "255.255.255.255",
            "::", "::1", "fc00::1", "fe80::1", "ff02::1",
            "2001:db8::1", "::ffff:127.0.0.1",
            "fe80::1%eth0", "2002:0808:0808::1",
        )
        for value in fixtures:
            with self.subTest(address=value):
                with self.assertRaises(FetchPolicyError):
                    public_address(value)

    def test_invalid_values_are_rejected_without_echo(self):
        for value in ("fictional-private-sentinel", "", "127.1", None, 42):
            with self.subTest(value_type=type(value).__name__):
                with self.assertRaises(FetchPolicyError) as caught:
                    public_address(value)
                self.assertEqual(
                    str(caught.exception), "Fetch destination rejected."
                )

    def test_one_nonpublic_answer_rejects_the_entire_set(self):
        for values in (
            ["8.8.8.8", "10.0.0.1"],
            ["::1", "2606:4700:4700::1111"],
        ):
            with self.assertRaises(FetchPolicyError):
                validate_addresses(values)

    def test_empty_and_malformed_answer_sets_are_rejected(self):
        for values in ([], None, "8.8.8.8", [None]):
            with self.subTest(value_type=type(values).__name__):
                with self.assertRaises(FetchPolicyError):
                    validate_addresses(values)

    def test_answers_are_deduplicated_in_resolver_order(self):
        self.assertEqual(
            validate_addresses(["8.8.8.8", "1.1.1.1", "8.8.8.8"]),
            ("8.8.8.8", "1.1.1.1"),
        )

    def test_resolver_iteration_failure_does_not_return_partial_results(self):
        def broken_answers():
            yield "8.8.8.8"
            raise RuntimeError("fictional-resolver-error")

        with self.assertRaises(FetchPolicyError):
            validate_addresses(broken_answers())


if __name__ == "__main__":
    unittest.main(verbosity=2)
