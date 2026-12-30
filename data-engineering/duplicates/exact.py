"""Deterministic, comparison-only normalization and exact matching (DE-T-032).

Reuses the approved PII normalization order from :mod:`pii.normalize`
(`digits_to_ascii` -> `strip_diacritics` -> `strip_tatweel` ->
`strip_invisible_marks`) for detection/comparison only. Canonical records are
never mutated. Additional comparison steps (NFKC, alef-variant unification, casefold,
whitespace collapse, Unicode punctuation removal) are local DE-T-032
algorithm choices, not an approved shared text contract. Alef unification
here is comparison-only and does not alter the PII regex contract.

NORMALIZATION_VERSION is a stable local algorithm-version label used by
calibration compatibility checks; changing any step requires bumping this
label and recalibrating.
"""

from __future__ import annotations

import unicodedata

from pii.normalize import (
    NORMALIZATION_ORDER,
    digits_to_ascii,
    strip_diacritics,
    strip_invisible_marks,
    strip_tatweel,
)

NORMALIZATION_VERSION = "de-comparison-normalize-v1"


def normalize_for_comparison(text: str) -> str:
    """Return a deterministic comparison key; never mutate the input."""

    if type(text) is not str:
        raise ValueError("comparison text must be a string")
    value = digits_to_ascii(text)
    value = strip_diacritics(value)
    value = strip_tatweel(value)
    value = strip_invisible_marks(value)
    value = unicodedata.normalize("NFKC", value)
    value = value.translate(str.maketrans({"إ": "ا", "أ": "ا", "آ": "ا"}))
    value = value.casefold()
    # Remove Unicode punctuation/symbol characters; retain letters, numbers,
    # marks, and whitespace so whitespace collapse remains deterministic.
    value = "".join(
        character
        for character in value
        if not unicodedata.category(character).startswith(("P", "S"))
    )
    return " ".join(value.split())


def exact_normalized_match(first: str, second: str) -> bool:
    """Return whether two strings are identical after comparison normalization."""

    return normalize_for_comparison(first) == normalize_for_comparison(second)


__all__ = [
    "NORMALIZATION_ORDER",
    "NORMALIZATION_VERSION",
    "exact_normalized_match",
    "normalize_for_comparison",
]
