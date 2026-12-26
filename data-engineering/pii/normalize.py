"""Normalization steps for the shared PII contract (detection only).

Master Spec v1.2.2 §12.1 / BD-92: the four steps run in exactly this order
`digits_to_ascii` -> `strip_diacritics` -> `strip_tatweel` ->
`strip_invisible_marks`, on the detection
path only. Replacement is applied to the ORIGINAL text through a mandatory
offset map (see engine.py). Alef unification is NOT a normalization step;
it happens inside each regex with `[اأإآ]`.

Digit scope (BD-92): ASCII, Arabic-Indic (U+0660..U+0669) and Persian
(U+06F0..U+06F9) only. Devanagari (U+0966..U+096F) is a known gap and is
deliberately NOT converted (false-negative case in cases.json).
"""

from __future__ import annotations

NORMALIZATION_ORDER: tuple[str, ...] = (
    "digits_to_ascii",
    "strip_diacritics",
    "strip_tatweel",
    "strip_invisible_marks",
)

# --- step 1: digits_to_ascii (1:1 character translation) --------------------

_DIGIT_TABLE: dict[int, int] = {}
for _i in range(10):
    _DIGIT_TABLE[0x0660 + _i] = ord("0") + _i  # Arabic-Indic  U+0660..U+0669
    _DIGIT_TABLE[0x06F0 + _i] = ord("0") + _i  # Persian       U+06F0..U+06F9
# Devanagari U+0966..U+096F intentionally absent (BD-92 known gap).
_DIGIT_TABLE = dict(_DIGIT_TABLE)

# --- step 2: strip_diacritics ----------------------------------------------
# Harakat/tanween/shadda/sukun (U+064B..U+0652) and superscript alef
# (U+0670). Letter-forming marks (maddah U+0653, hamza above U+0654,
# hamza below U+0655 and the subscript/inverted marks U+0656..U+065F) are
# NOT stripped: removing them would unify alef/hamza forms, which the
# contract assigns to the regex itself (`[اأإآ]`), not to normalization.
DIACRITIC_CHARS: frozenset[str] = frozenset(
    [chr(_c) for _c in range(0x064B, 0x0653)] + [chr(0x0670)]
)

# --- step 3: strip_tatweel --------------------------------------------------
TATWEEL: str = "\u0640"

# --- step 4: strip_invisible_marks (BD-95; detection only) -------------------
# Exact allow-list: 22 BMP code points; do not broaden to all Unicode Cf.
INVISIBLE_MARK_CHARS: frozenset[str] = frozenset(
    [chr(0x00AD), chr(0x061C)]
    + [chr(_c) for _c in range(0x200B, 0x2010)]
    + [chr(_c) for _c in range(0x202A, 0x202F)]
    + [chr(_c) for _c in range(0x2060, 0x2065)]
    + [chr(_c) for _c in range(0x2066, 0x206A)]
    + [chr(0xFEFF)]
)


def digits_to_ascii(text: str) -> str:
    """Convert Arabic-Indic and Persian digits to ASCII (BD-92)."""
    return text.translate(_DIGIT_TABLE)


def strip_diacritics(text: str) -> str:
    """Remove Arabic vowel marks; keep letter-forming marks (see module)."""
    if not any(ch in DIACRITIC_CHARS for ch in text):
        return text
    return "".join(ch for ch in text if ch not in DIACRITIC_CHARS)


def strip_tatweel(text: str) -> str:
    """Remove tatweel (U+0640)."""
    return text.replace(TATWEEL, "")


def strip_invisible_marks(text: str) -> str:
    """Remove the exact BD-95 invisible-mark allow-list for detection only."""
    if not any(ch in INVISIBLE_MARK_CHARS for ch in text):
        return text
    return "".join(ch for ch in text if ch not in INVISIBLE_MARK_CHARS)


_STEPS = {
    "digits_to_ascii": digits_to_ascii,
    "strip_diacritics": strip_diacritics,
    "strip_tatweel": strip_tatweel,
    "strip_invisible_marks": strip_invisible_marks,
}

_REMOVED_CHARS_BY_STEP = {
    "strip_diacritics": DIACRITIC_CHARS,
    "strip_tatweel": frozenset({TATWEEL}),
    "strip_invisible_marks": INVISIBLE_MARK_CHARS,
}


def normalize(text: str, steps: tuple[str, ...] = NORMALIZATION_ORDER) -> str:
    """Apply the contract steps in order; return the normalized text."""
    for step in steps:
        text = _STEPS[step](text)
    return text


def normalize_with_map(
    text: str, steps: tuple[str, ...] = NORMALIZATION_ORDER
) -> tuple[str, list[int]]:
    """Normalize and build the mandatory offset map.

    Returns ``(normalized, origins)`` where ``origins[i]`` is the index in
    ``text`` of the original character that produced ``normalized[i]``.
    Every normalized character maps to exactly one original character
    (digit conversion is 1:1; the other steps only delete), so ``origins``
    is strictly increasing. Deletions (diacritics, tatweel, invisible marks) produce no
    normalized character; deleted characters that fall outside a matched
    span remain visible in the final output.
    """
    current = text
    origins = list(range(len(text)))
    for step in steps:
        fn = _STEPS[step]
        if step == "digits_to_ascii":
            current = "".join(fn(ch) for ch in current)
            # origins unchanged: pure 1:1 substitution
        else:
            remove = _REMOVED_CHARS_BY_STEP[step]
            kept: list[int] = []
            chars: list[str] = []
            for idx, ch in enumerate(current):
                if ch not in remove:
                    chars.append(ch)
                    kept.append(origins[idx])
            current = "".join(chars)
            origins = kept
    return current, origins


def to_utf16_view(text: str, origins: list[int]) -> tuple[str, list[int]]:
    """Re-encode `text` as UTF-16 code units (.NET string semantics).

    .NET strings are UTF-16 and its bounded quantifiers count code units, so
    an astral character (U+10000..U+10FFFF, e.g. an emoji) counts as 2 there
    but as 1 code point in Python `re`. Running the patterns over this view
    reproduces .NET's counting in the Python reference.

    Both halves of a surrogate pair map back to the same original index, so
    the returned origins list is non-decreasing (equal only for a pair) and
    mapping a span back to original offsets still returns the whole astral
    character. The view is for detection only; output is rebuilt from the
    original text.
    """
    chars: list[str] = []
    units: list[int] = []
    for ch, origin in zip(text, origins):
        cp = ord(ch)
        if cp > 0xFFFF:
            cp -= 0x10000
            chars.append(chr(0xD800 + (cp >> 10)))   # high surrogate
            chars.append(chr(0xDC00 + (cp & 0x3FF)))  # low surrogate
            units.append(origin)
            units.append(origin)
        else:
            chars.append(ch)
            units.append(origin)
    return "".join(chars), units
