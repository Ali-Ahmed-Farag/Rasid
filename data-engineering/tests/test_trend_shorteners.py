"""DE-T-100 shortener loader tests with temporary synthetic fixtures only."""

from __future__ import annotations

import inspect
import sys
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from trends.shorteners import (  # noqa: E402
    ShortenerRegistryError,
    load_shorteners,
)


class ShortenerLoaderTests(unittest.TestCase):
    def setUp(self) -> None:
        super().setUp()  # type: ignore[misc]
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def write_file(self, content: str | bytes, name: str = "shorteners.txt") -> Path:
        path = self.dir / name
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        return path

    def test_valid_version_and_domains(self) -> None:
        path = self.write_file("alpha.example\nbeta.example\n")

        registry = load_shorteners(path, "shorteners.v1")

        self.assertEqual(registry.version, "shorteners.v1")
        self.assertEqual(
            registry.domains,
            frozenset({"alpha.example", "beta.example"}),
        )
        self.assertIsInstance(registry.domains, frozenset)

    def test_signature_requires_explicit_path_and_version(self) -> None:
        parameters = inspect.signature(load_shorteners).parameters
        self.assertIs(parameters["path"].default, inspect.Parameter.empty)
        self.assertIs(parameters["version"].default, inspect.Parameter.empty)

    def test_blank_lines_are_ignored(self) -> None:
        path = self.write_file("\n  \nalpha.example\n\n\t\nbeta.example\n\n")

        registry = load_shorteners(path, "shorteners.v2")

        self.assertEqual(
            registry.domains,
            frozenset({"alpha.example", "beta.example"}),
        )

    def test_empty_and_blank_only_files_are_rejected(self) -> None:
        for content in (b"", " \n\n\t\n"):
            with self.subTest(content=content):
                path = self.write_file(content, "empty.txt")
                with self.assertRaises(ShortenerRegistryError):
                    load_shorteners(path, "shorteners.v1")

    def test_case_is_normalized_to_lowercase(self) -> None:
        path = self.write_file("  Alpha.EXAMPLE  \nBETA.example\n")

        registry = load_shorteners(path, "shorteners.v1")

        self.assertEqual(
            registry.domains,
            frozenset({"alpha.example", "beta.example"}),
        )

    def test_punycode_domains_are_supported(self) -> None:
        path = self.write_file("xn--mnchen-3ya.de\nXN--MNCHEN-3YA.example\n")

        registry = load_shorteners(path, "shorteners.v1")

        self.assertEqual(
            registry.domains,
            frozenset({"xn--mnchen-3ya.de", "xn--mnchen-3ya.example"}),
        )

    def test_duplicate_domains_after_normalization_are_rejected(self) -> None:
        path = self.write_file("Example.COM\nexample.com\n")

        with self.assertRaises(ShortenerRegistryError):
            load_shorteners(path, "shorteners.v1")

    def test_invalid_versions_are_rejected(self) -> None:
        path = self.write_file("alpha.example\n")
        invalid_versions = (
            "v1",
            "shorteners.v0",
            "shorteners.v01",
            "shorteners.v1.0",
            "SHORTENERS.V1",
            "shorteners.v1 ",
            "",
            None,
            1,
        )
        for version in invalid_versions:
            with self.subTest(version=version):
                with self.assertRaises(ShortenerRegistryError):
                    load_shorteners(path, version)  # type: ignore[arg-type]

    def test_invalid_utf8_is_rejected(self) -> None:
        path = self.write_file(b"alpha.example\n\xff\n")

        with self.assertRaises(ShortenerRegistryError):
            load_shorteners(path, "shorteners.v1")

    def test_url_instead_of_domain_is_rejected(self) -> None:
        path = self.write_file("https://alpha.example/path\n")

        with self.assertRaises(ShortenerRegistryError):
            load_shorteners(path, "shorteners.v1")

    def test_scheme_port_path_wildcard_and_malformed_labels_are_rejected(self) -> None:
        invalid_entries = (
            "https://alpha.example",
            "alpha.example:8080",
            "alpha.example/path",
            "alpha.example?query=1",
            "alpha.example#fragment",
            "user@alpha.example",
            "*.alpha.example",
            "-alpha.example",
            "alpha-.example",
            "alpha..example",
            ".alpha.example",
            "alpha.example.",
            "al_pha.example",
            "alpha.c",
            "alpha.123",
            "localhost",
            "xn--.com",
            "a" * 64 + ".com",
            ".".join(["a" * 63] * 4 + ["com"]),
        )
        for entry in invalid_entries:
            with self.subTest(entry=entry):
                path = self.write_file(entry + "\n", "invalid.txt")
                with self.assertRaises(ShortenerRegistryError):
                    load_shorteners(path, "shorteners.v1")

    def test_internal_whitespace_is_rejected(self) -> None:
        for entry in ("al pha.example", "alpha .example", "alpha. example", "alpha.example\tpath"):
            with self.subTest(entry=entry):
                path = self.write_file(entry + "\n", "whitespace.txt")
                with self.assertRaises(ShortenerRegistryError):
                    load_shorteners(path, "shorteners.v1")

    def test_missing_file_is_rejected(self) -> None:
        with self.assertRaises(ShortenerRegistryError):
            load_shorteners(self.dir / "missing.txt", "shorteners.v1")

    def test_returned_registry_cannot_be_mutated(self) -> None:
        path = self.write_file("alpha.example\n")
        registry = load_shorteners(path, "shorteners.v1")

        with self.assertRaises(FrozenInstanceError):
            registry.version = "shorteners.v2"  # type: ignore[misc]
        with self.assertRaises(AttributeError):
            registry.domains.add("beta.example")  # type: ignore[attr-defined]


if __name__ == "__main__":
    unittest.main()
