"""Strict syntactic loader for a versioned shortener-domain list.

A successful parse proves only that the supplied UTF-8 text satisfies the
loader's syntactic rules. It does not approve the list's source, licence,
provenance, coverage, evidence, or owner approval.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_VERSION_RE = re.compile(r"shorteners\.v[1-9][0-9]*")
_LABEL_RE = re.compile(r"[a-z0-9-]+")
_MAX_DOMAIN_LENGTH = 253
_MAX_LABEL_LENGTH = 63
_MIN_TLD_LENGTH = 2


class ShortenerRegistryError(ValueError):
    """The version, file, encoding, or domain syntax is invalid."""


@dataclass(frozen=True)
class ShortenerRegistry:
    """Immutable syntactically validated shortener domains and version."""

    version: str
    domains: frozenset[str]


def _validate_version(version: object) -> str:
    if not isinstance(version, str) or _VERSION_RE.fullmatch(version) is None:
        raise ShortenerRegistryError("version must match shorteners.vN")
    return version


def _validate_punycode_label(label: str, line_number: int) -> None:
    if len(label) <= 4:
        raise ShortenerRegistryError(f"line {line_number}: invalid punycode label")
    try:
        decoded = label.encode("ascii").decode("idna")
    except (UnicodeError, ValueError):
        raise ShortenerRegistryError(
            f"line {line_number}: invalid punycode label"
        ) from None
    if not decoded or "." in decoded:
        raise ShortenerRegistryError(f"line {line_number}: invalid punycode label")
    try:
        reencoded = decoded.encode("idna").decode("ascii").lower()
    except (UnicodeError, ValueError):
        raise ShortenerRegistryError(
            f"line {line_number}: invalid punycode label"
        ) from None
    if reencoded != label:
        raise ShortenerRegistryError(f"line {line_number}: invalid punycode label")


def _validate_domain(entry: str, line_number: int) -> None:
    def fail(reason: str) -> None:
        raise ShortenerRegistryError(f"line {line_number}: {reason}")

    if not entry.isascii():
        fail("domain must be ASCII or punycode")
    if len(entry) > _MAX_DOMAIN_LENGTH:
        fail("domain exceeds 253 characters")

    labels = entry.split(".")
    if len(labels) < 2:
        fail("domain must contain at least two labels")

    for label in labels:
        if not 1 <= len(label) <= _MAX_LABEL_LENGTH:
            fail("domain label length is invalid")
        if label.startswith("-") or label.endswith("-"):
            fail("domain label must not start or end with a hyphen")
        if _LABEL_RE.fullmatch(label) is None:
            fail("domain label contains invalid characters")
        if label.startswith("xn--"):
            _validate_punycode_label(label, line_number)

    top_label = labels[-1]
    if len(top_label) < _MIN_TLD_LENGTH:
        fail("top-level domain label is too short")
    if top_label.isdigit():
        fail("top-level domain label must not be numeric")


def load_shorteners(path: str | Path, version: str) -> ShortenerRegistry:
    """Load and syntactically validate one explicit versioned domain file.

    Blank lines are ignored. Every non-blank line must contain exactly one
    valid ASCII/punycode domain after stripping surrounding whitespace and
    lowercasing. Malformed entries and duplicates after normalization are
    rejected; no malformed entry is silently ignored.
    """

    validated_version = _validate_version(version)

    if path is None or isinstance(path, (bytes, bytearray)):
        raise ShortenerRegistryError("path must be an explicit file path")
    if isinstance(path, str) and not path:
        raise ShortenerRegistryError("path must be an explicit file path")
    try:
        file_path = Path(path)
    except (TypeError, ValueError, RuntimeError):
        raise ShortenerRegistryError("path must be an explicit file path") from None

    try:
        raw = file_path.read_bytes()
    except OSError:
        raise ShortenerRegistryError(f"shorteners file cannot be read: {file_path}") from None

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ShortenerRegistryError("shorteners file is not valid UTF-8") from None

    domains: set[str] = set()
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        if not raw_line.strip():
            continue
        entry = raw_line.strip().lower()
        if any(character.isspace() for character in entry):
            raise ShortenerRegistryError(f"line {line_number}: internal whitespace")
        _validate_domain(entry, line_number)
        if entry in domains:
            raise ShortenerRegistryError(f"line {line_number}: duplicate domain")
        domains.add(entry)

    if not domains:
        raise ShortenerRegistryError("shorteners file contains no domains")

    return ShortenerRegistry(version=validated_version, domains=frozenset(domains))


__all__ = [
    "ShortenerRegistry",
    "ShortenerRegistryError",
    "load_shorteners",
]
