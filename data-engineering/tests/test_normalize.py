"""Areas 6-9: normalization order, digit scripts, offset map.

Standard library only (unittest). No network, no external services.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pii.normalize import (  # noqa: E402
    DIACRITIC_CHARS,
    INVISIBLE_MARK_CHARS,
    NORMALIZATION_ORDER,
    TATWEEL,
    normalize,
    normalize_with_map,
)

FATHA = "\u064b"
TATWEEL_CH = "\u0640"


class NormalizationOrderTests(unittest.TestCase):
    def test_contract_order_is_exact(self) -> None:
        self.assertEqual(
            NORMALIZATION_ORDER,
            ("digits_to_ascii", "strip_diacritics", "strip_tatweel", "strip_invisible_marks"),
        )

    def test_default_runs_all_three_steps(self) -> None:
        text = "\u0660" + FATHA + TATWEEL_CH + "\u200e"
        self.assertEqual(normalize(text), "0")

    def test_steps_run_in_the_given_sequence(self) -> None:
        # digits only: the diacritic must survive
        self.assertEqual(normalize("\u0660" + FATHA, ("digits_to_ascii",)), "0" + FATHA)
        # tatweel only: the digit must survive
        self.assertEqual(
            normalize("\u0660" + TATWEEL_CH, ("strip_tatweel",)),
            "\u0660",
        )
        self.assertEqual(normalize("A\u200eB", ("strip_invisible_marks",)), "AB")

    def test_unknown_step_is_rejected(self) -> None:
        with self.assertRaises(KeyError):
            normalize("x", ("digits_to_ascii", "not_a_step"))


class DigitScriptTests(unittest.TestCase):
    def test_ascii_digits_unchanged(self) -> None:
        self.assertEqual(normalize("0123456789"), "0123456789")

    def test_arabic_indic_digits_converted(self) -> None:
        self.assertEqual(normalize("\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669"), "0123456789")

    def test_persian_digits_converted(self) -> None:
        self.assertEqual(normalize("\u06f0\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9"), "0123456789")

    def test_devanagari_digits_are_a_known_gap(self) -> None:
        # BD-92: Devanagari is outside v1 and must NOT be converted.
        devanagari = "\u0966\u0967\u0968\u0969\u096a\u096b\u096c\u096d\u096e\u096f"
        self.assertEqual(normalize(devanagari), devanagari)

    def test_mixed_scripts(self) -> None:
        self.assertEqual(normalize("a\u0660b\u06f1c2"), "a0b1c2")

    def test_no_silent_expansion_to_other_scripts(self) -> None:
        # Thai, Bengali and other numeral shapes are out of scope too.
        self.assertEqual(normalize("\u0e50"), "\u0e50")
        self.assertEqual(normalize("\u09e6"), "\u09e6")


class DiacriticAndTatweelTests(unittest.TestCase):
    def test_harakat_removed(self) -> None:
        # meem + fatha + ra + sukun + ha + fatha + ba + fatha + alef
        text = "م\u064eر\u0652ح\u064eب\u064eا"
        self.assertEqual(normalize(text), "مرحبا")

    def test_tatweel_removed(self) -> None:
        text = "مرح\u0640\u0640\u0640با"
        self.assertEqual(normalize(text), "مرحبا")

    def test_alef_forms_survive_normalization(self) -> None:
        # Alef unification belongs to the regex (`[اأإآ]`), not to normalization.
        for ch in "اأإآ":
            self.assertEqual(normalize(ch), ch)

    def test_letter_forming_marks_are_not_stripped(self) -> None:
        # maddah / hamza-above are kept so `[اأإآ]` keeps working
        self.assertEqual(normalize("\u0622"), "\u0622")  # alef with maddah
        self.assertEqual(normalize("\u0623"), "\u0623")  # alef with hamza above

    def test_latin_text_untouched(self) -> None:
        self.assertEqual(normalize("Café 123"), "Café 123")

    def test_diacritic_and_tatweel_sets_are_disjoint_from_digits(self) -> None:
        self.assertFalse(DIACRITIC_CHARS & {TATWEEL})
        self.assertFalse(DIACRITIC_CHARS & {"0", "1"})


class InvisibleMarkTests(unittest.TestCase):
    def test_exact_allow_list_contains_22_bd95_code_points(self) -> None:
        expected = frozenset(
            [chr(0x00AD), chr(0x061C)]
            + [chr(c) for c in range(0x200B, 0x2010)]
            + [chr(c) for c in range(0x202A, 0x202F)]
            + [chr(c) for c in range(0x2060, 0x2065)]
            + [chr(c) for c in range(0x2066, 0x206A)]
            + [chr(0xFEFF)]
        )
        self.assertEqual(INVISIBLE_MARK_CHARS, expected)
        self.assertEqual(len(INVISIBLE_MARK_CHARS), 22)

    def test_only_allowlisted_marks_are_removed(self) -> None:
        marked = "A" + "".join(sorted(INVISIBLE_MARK_CHARS)) + "B"
        self.assertEqual(normalize(marked, ("strip_invisible_marks",)), "AB")
        self.assertEqual(normalize("A\u200aB", ("strip_invisible_marks",)), "A\u200aB")


class OffsetMapTests(unittest.TestCase):
    def test_map_length_matches_normalized_text(self) -> None:
        text = "سَلَام ٠١٠"
        norm, origins = normalize_with_map(text)
        self.assertEqual(len(norm), len(origins))

    def test_map_is_strictly_increasing(self) -> None:
        text = "سَلَامـــ ٠١٠ ۱۲"
        _, origins = normalize_with_map(text)
        self.assertTrue(all(a < b for a, b in zip(origins, origins[1:])))

    def test_map_agrees_with_normalize(self) -> None:
        text = "هَٰت ٠١٢ـــ"
        norm, origins = normalize_with_map(text)
        self.assertEqual(norm, normalize(text))
        self.assertEqual(len(norm), len(origins))

    def test_map_indexes_the_original_characters(self) -> None:
        text = "a\u0661b"
        norm, origins = normalize_with_map(text)
        self.assertEqual(norm, "a1b")
        self.assertEqual([text[i] for i in origins], ["a", "\u0661", "b"])

    def test_deleted_diacritic_has_no_origin(self) -> None:
        text = "a" + FATHA + "b"
        norm, origins = normalize_with_map(text)
        self.assertEqual(norm, "ab")
        self.assertEqual(origins, [0, 2])

    def test_deleted_tatweel_has_no_origin(self) -> None:
        text = "\u0627" + TATWEEL_CH + "\u0644"
        norm, origins = normalize_with_map(text)
        self.assertEqual(norm, "\u0627\u0644")
        self.assertEqual(origins, [0, 2])

    def test_deleted_invisible_mark_has_no_origin(self) -> None:
        text = "a\u200eb"
        norm, origins = normalize_with_map(text)
        self.assertEqual(norm, "ab")
        self.assertEqual(origins, [0, 2])

    def test_digit_conversion_keeps_position_one_to_one(self) -> None:
        text = "\u0660\u06f12"
        norm, origins = normalize_with_map(text)
        self.assertEqual(norm, "012")
        self.assertEqual(origins, [0, 1, 2])
        self.assertEqual([text[i] for i in origins], ["\u0660", "\u06f1", "2"])

    def test_empty_text(self) -> None:
        norm, origins = normalize_with_map("")
        self.assertEqual(norm, "")
        self.assertEqual(origins, [])


if __name__ == "__main__":
    unittest.main()
