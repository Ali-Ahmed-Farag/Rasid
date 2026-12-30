"""Partial Redaction Guard and UTF-16 code-unit semantics (DE-T-050).

Approved 2026-12-20:
- UTF-16 semantics: bounded quantifiers count UTF-16 code units (.NET string
  semantics); the Python reference runs detection on a surrogate-pair view.
- address_labeled runs to the end of the line (`[^\\n]*`).
- Partial Redaction Guard on merged BD-90 spans for seven labeled patterns;
  a guarded span must be followed by an approved delimiter or end of input.

The failure cases on the guarded patterns live here (they raise
ScrubFailedError) and are NOT added to cases.json; cases.json gets
success cases plus — since DS-15 — explicit ``expectFailure: true``
cases, which pass only on the canonical ScrubFailedError. Backend must
mirror both scenario sets in its .NET tests.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pii.engine import (  # noqa: E402
    ALLOWED_DELIMITERS,
    GUARDED_PATTERN_IDS,
    ScrubFailedError,
    find_raw_matches,
    merge_matches,
    scrub,
)
from pii.loader import Pattern, PatternSet, load_patterns  # noqa: E402
from pii.normalize import normalize_with_map, to_utf16_view  # noqa: E402

PATTERNS_PATH = Path(__file__).resolve().parents[1] / "contracts" / "pii" / "patterns.json"
SHIPPED = load_patterns(PATTERNS_PATH)

EMOJI = "\U0001f600"  # U+1F600, one code point / two UTF-16 code units


def make_set(*specs: tuple[str, str, str]) -> PatternSet:
    patterns = tuple(
        Pattern(id=pid, regex=regex, compiled=re.compile(regex), replacement=repl)
        for pid, regex, repl in specs
    )
    return PatternSet(version="test", patterns=patterns)


class Utf16ViewTests(unittest.TestCase):
    def test_astral_char_expands_to_two_units(self) -> None:
        view, origins = to_utf16_view(f"a{EMOJI}b", [0, 1, 2])
        self.assertEqual(len(view), 4)          # 1 + 2 + 1 UTF-16 code units
        self.assertEqual(origins, [0, 1, 1, 2])  # both halves map to the emoji
        self.assertEqual(view[1], "\ud83d")      # high surrogate
        self.assertEqual(view[2], "\ude00")      # low surrogate

    def test_bmp_only_text_is_unchanged(self) -> None:
        text = "مرحبا abc"
        view, origins = to_utf16_view(text, list(range(len(text))))
        self.assertEqual(view, text)
        self.assertEqual(origins, list(range(len(text))))

    def test_origins_are_non_decreasing(self) -> None:
        text = f"{EMOJI}{EMOJI}ab{EMOJI}"
        view, origins = to_utf16_view(text, list(range(len(text))))
        self.assertEqual(len(view), len(origins))
        self.assertTrue(all(a <= b for a, b in zip(origins, origins[1:])))
        self.assertTrue(all(a < b for a, b in zip(origins, origins[1:]) if a != b))


class Utf16QuantifierTests(unittest.TestCase):
    """The bounded quantifiers count UTF-16 code units, as .NET does."""

    def test_astral_inside_bounded_span_is_redacted(self) -> None:
        out = scrub(f"token abc{EMOJI}defgh12", SHIPPED)
        self.assertEqual(out, "[TOKEN]")

    def test_value_exactly_at_the_maximum_passes(self) -> None:
        # token value = 1 + {7,127} = at most 128 code units
        self.assertEqual(scrub("token " + "a" * 128, SHIPPED), "[TOKEN]")

    def test_value_over_the_maximum_fails_closed(self) -> None:
        with self.assertRaises(ScrubFailedError):
            scrub("token " + "a" * 129, SHIPPED)

    def test_utf16_counting_differs_from_python_code_points(self) -> None:
        # 127 'a' + emoji = 129 code units (over the bound -> truncated ->
        # the next unit is a lone low surrogate) but only 128 code points,
        # which plain Python counting would accept. UTF-16 semantics must fail.
        with self.assertRaises(ScrubFailedError):
            scrub("token " + "a" * 127 + EMOJI, SHIPPED)

    def test_astral_offsets_are_preserved(self) -> None:
        text = f"{EMOJI} 01012345678 ok"
        normalized, origins = normalize_with_map(text)
        view, view_origins = to_utf16_view(normalized, origins)
        spans = merge_matches(find_raw_matches(view, SHIPPED.patterns))
        self.assertEqual(len(spans), 1)
        span = spans[0]
        orig_start, orig_end = view_origins[span.start], view_origins[span.end - 1] + 1
        self.assertEqual(text[orig_start:orig_end], "01012345678")
        self.assertEqual(scrub(text, SHIPPED), f"{EMOJI} [PHONE] ok")

    def test_arabic_text_with_emoji_keeps_offsets(self) -> None:
        text = f"مرحبا {EMOJI} 01012345678 نهاية"
        self.assertEqual(scrub(text, SHIPPED), f"مرحبا {EMOJI} [PHONE] نهاية")


class GuardScopeTests(unittest.TestCase):
    def test_guarded_ids_are_exactly_the_approved_seven(self) -> None:
        self.assertEqual(
            GUARDED_PATTERN_IDS,
            {
                "token_labeled",
                "password_labeled",
                "session_labeled",
                "secret_labeled",
                "id_labeled",
                "account_labeled",
                "card_labeled",
            },
        )

    def test_allowed_delimiters_are_the_approved_list(self) -> None:
        self.assertEqual(
            ALLOWED_DELIMITERS,
            set(" \t\u00a0\n\r\u060c.;:!\u061f,?"),
        )


class GuardDelimiterTests(unittest.TestCase):
    """A guarded span must be followed by an approved delimiter or end."""

    def setUp(self) -> None:
        self.ps = make_set(("token_labeled", "tok[0-9]{3}", "[TOKEN]"))

    def test_every_delimiter_is_accepted(self) -> None:
        for delim in sorted(ALLOWED_DELIMITERS):
            with self.subTest(delim=hex(ord(delim))):
                self.assertEqual(scrub(f"tok123{delim}z", self.ps), f"[TOKEN]{delim}z")

    def test_end_of_input_is_accepted(self) -> None:
        self.assertEqual(scrub("tok123", self.ps), "[TOKEN]")

    def test_non_delimiter_raises(self) -> None:
        for tail in ("z", "9", "_", "[", "😀"):
            with self.subTest(tail=tail):
                with self.assertRaises(ScrubFailedError):
                    scrub(f"tok123{tail}", self.ps)

    def test_message_carries_the_pattern_id_only(self) -> None:
        with self.assertRaises(ScrubFailedError) as ctx:
            scrub("tok123z-sensitive-tail", self.ps)
        self.assertEqual(ctx.exception.pattern_id, "token_labeled")
        self.assertNotIn("sensitive-tail", str(ctx.exception))

    def test_real_id_value_followed_by_punctuation_passes(self) -> None:
        self.assertEqual(scrub("id 123456, next", SHIPPED), "[ID], next")
        self.assertEqual(scrub("id 123456\u060c next", SHIPPED), "[ID]\u060c next")


class GuardMergeTests(unittest.TestCase):
    """The guard runs once on merged BD-90 spans and keeps every contributor."""

    def test_guarded_contributor_survives_span_extension(self) -> None:
        ps = make_set(
            ("token_labeled", "tok[0-9]{3}", "[TOKEN]"),
            ("email", "[0-9]{6}", "[EMAIL]"),
        )
        spans = merge_matches(find_raw_matches("tok123456", ps.patterns))
        self.assertEqual(len(spans), 1)
        self.assertEqual(spans[0].guard_ids, frozenset({"token_labeled"}))
        self.assertEqual(spans[0].replacement, "[TOKEN]")

    def test_guarded_contributor_survives_a_containing_match(self) -> None:
        # email starts first and is longer, so token sits fully inside it.
        ps = make_set(
            ("token_labeled", "tok[0-9]{3}", "[TOKEN]"),
            ("email", "[A-Za-z0-9]{10}", "[EMAIL]"),
        )
        spans = merge_matches(find_raw_matches("tok1234567", ps.patterns))
        self.assertEqual(len(spans), 1)
        self.assertEqual(spans[0].guard_ids, frozenset({"token_labeled"}))

    def test_all_guarded_contributors_are_kept(self) -> None:
        ps = make_set(
            ("token_labeled", "tok[0-9]{3}", "[TOKEN]"),
            ("secret_labeled", "[0-9]{4}", "[SECRET]"),
        )
        spans = merge_matches(find_raw_matches("tok1234", ps.patterns))
        self.assertEqual(
            spans[0].guard_ids, frozenset({"token_labeled", "secret_labeled"})
        )

    def test_error_id_is_deterministic(self) -> None:
        # both guarded; 'secret_labeled' is the first id alphabetically
        ps = make_set(
            ("token_labeled", "tok[0-9]{3}", "[TOKEN]"),
            ("secret_labeled", "[0-9]{4}", "[SECRET]"),
        )
        with self.assertRaises(ScrubFailedError) as ctx:
            scrub("tok1234z", ps)
        self.assertEqual(ctx.exception.pattern_id, "secret_labeled")

    def test_guarded_span_ending_on_delimiter_passes(self) -> None:
        ps = make_set(
            ("token_labeled", "tok[0-9]{3}", "[TOKEN]"),
            ("email", "[0-9]{6}", "[EMAIL]"),
        )
        self.assertEqual(scrub("tok123456 z", ps), "[TOKEN] z")

    def test_guarded_span_ending_on_non_delimiter_fails(self) -> None:
        ps = make_set(
            ("token_labeled", "tok[0-9]{3}", "[TOKEN]"),
            ("email", "[0-9]{6}", "[EMAIL]"),
        )
        with self.assertRaises(ScrubFailedError):
            scrub("tok123456z", ps)

    def test_guarded_match_reaching_the_span_end_is_checked(self) -> None:
        # token reaches the merged end (7) even though email wins the
        # placeholder; the non-delimiter after it must still fail closed.
        ps = make_set(
            ("email", "abc", "[EMAIL]"),
            ("token_labeled", "c1234", "[TOKEN]"),
        )
        with self.assertRaises(ScrubFailedError):
            scrub("abc1234z", ps)


class GuardedContinuationTests(unittest.TestCase):
    """Real-pattern regression: a guarded value can continue past the span."""

    def test_continuation_beyond_merged_span_fails(self) -> None:
        # token's 128-unit bound cuts the value at 134; the email match extends
        # the merged span to 140; "_SECRET9" continues the token-like value and
        # must not stay visible.
        text = "token " + "a" * 128 + "@x.com" + "_SECRET9"
        with self.assertRaises(ScrubFailedError):
            scrub(text, SHIPPED)

    def test_delimiter_after_merged_span_still_passes(self) -> None:
        text = "token " + "a" * 128 + "@x.com" + " _SECRET9"
        self.assertEqual(scrub(text, SHIPPED), "[TOKEN] _SECRET9")


class GuardExemptionTests(unittest.TestCase):
    """address_labeled, email, phone_* and token_jwt are not guarded."""

    def test_exempt_patterns_are_not_guarded(self) -> None:
        for pid, regex, repl, sample in (
            ("email", "EM[0-9]+", "[EMAIL]", "EM123z"),
            ("phone_eg_local", "PH[0-9]+", "[PHONE]", "PH123z"),
            ("address_labeled", "AD[0-9]+", "[ADDRESS]", "AD123z"),
            ("token_jwt", "JW[0-9]+", "[TOKEN]", "JW123z"),
        ):
            with self.subTest(pattern=pid):
                ps = make_set((pid, regex, repl))
                # 'z' immediately after the match: no guard for exempt ids
                self.assertEqual(scrub(sample, ps), f"{repl}z")


class NormalizationBeforeGuardTests(unittest.TestCase):
    """Diacritics/tatweel are removed before the delimiter check."""

    def test_diacritic_after_value_is_removed_by_normalization(self) -> None:
        # the approved regression: value `abc12345` followed by U+064E
        self.assertEqual(scrub("token abc12345\u064e", SHIPPED), "[TOKEN]\u064e")

    def test_tatweel_after_value_is_removed_by_normalization(self) -> None:
        self.assertEqual(scrub("token abc12345\u0640", SHIPPED), "[TOKEN]\u0640")

    def test_diacritic_inside_digits_keeps_guard_happy(self) -> None:
        self.assertEqual(scrub("secret abc1234567\u064e", SHIPPED), "[SECRET]\u064e")


class AddressToEndOfLineTests(unittest.TestCase):
    def test_address_runs_to_end_of_line(self) -> None:
        self.assertEqual(
            scrub("address: 5 Main Street, Cairo\nnext line", SHIPPED),
            "[ADDRESS]\nnext line",
        )

    def test_no_tail_is_left_exposed(self) -> None:
        tail = "x" * 120  # longer than the old {5,70} bound
        self.assertEqual(scrub(f"address: {tail}", SHIPPED), "[ADDRESS]")

    def test_arabic_address_to_end_of_line(self) -> None:
        self.assertEqual(
            scrub("العنوان: ١٥ شارع التحرير، القاهرة\nسطر تالٍ", SHIPPED),
            "[ADDRESS]\nسطر تالٍ",
        )


class NationalIdTests(unittest.TestCase):
    """Egyptian National ID with the approved Arabic labels (DS14)."""

    DIGITS = re.compile(r"[0-9\u0660-\u0669\u06f0-\u06f9]")

    def test_arabic_label_redacts_the_whole_value(self) -> None:
        out = scrub("الرقم القومي: 29901011234567", SHIPPED)
        self.assertEqual(out, "[ID]")
        self.assertIsNone(self.DIGITS.search(out))

    def test_short_arabic_label(self) -> None:
        self.assertEqual(scrub("رقم قومي 29901011234567", SHIPPED), "[ID]")

    def test_supported_space_between_words(self) -> None:
        self.assertEqual(scrub("الرقم\u00a0القومي: 29901011234567", SHIPPED), "[ID]")

    def test_punctuation_after_value_passes(self) -> None:
        self.assertEqual(
            scrub("الرقم القومي: 29901011234567, شكرا", SHIPPED), "[ID], شكرا"
        )

    def test_overlap_with_phone_wins_as_id(self) -> None:
        # the value starts with 01, so phone_eg_local also matches a prefix;
        # the ID span starts first and wins, and no digit may remain
        out = scrub("الرقم القومي: 01011234567890", SHIPPED)
        self.assertEqual(out, "[ID]")
        self.assertIsNone(self.DIGITS.search(out))

    def test_guard_fails_on_continuation(self) -> None:
        with self.assertRaises(ScrubFailedError):
            scrub("الرقم القومي: 29901011234567x", SHIPPED)

    def test_unlabeled_national_id_is_a_known_gap(self) -> None:
        # DS15 superseded this pin (Phone Numeric-Fragment Guard): the
        # unlabeled National ID still has no id_labeled match, but the
        # phone fragment match now FAILS CLOSED instead of leaking the
        # leading digits as "299[PHONE]". Labeled IDs above are unaffected.
        with self.assertRaises(ScrubFailedError):
            scrub("29901011234567", SHIPPED)


class NoPartialValueVisibleTests(unittest.TestCase):
    """A truncated guarded value must raise, never leak its tail."""

    def test_id_over_20_digits_raises(self) -> None:
        with self.assertRaises(ScrubFailedError):
            scrub("id 123456789012345678901", SHIPPED)

    def test_card_over_19_digits_raises(self) -> None:
        with self.assertRaises(ScrubFailedError):
            scrub("card " + "4" * 20, SHIPPED)

    def test_account_over_34_chars_raises(self) -> None:
        with self.assertRaises(ScrubFailedError):
            scrub("account " + "A" * 35, SHIPPED)

    def test_values_within_bounds_pass(self) -> None:
        self.assertEqual(scrub("id " + "1" * 20, SHIPPED), "[ID]")
        self.assertEqual(scrub("card " + "4" * 19, SHIPPED), "[CARD]")
        self.assertEqual(scrub("account " + "A" * 34, SHIPPED), "[ACCOUNT]")


class PhoneNumericFragmentGuardTests(unittest.TestCase):
    """DS-15: a phone match that is only a fragment of a longer numeric
    sequence must fail closed (canonical ScrubFailedError, no partial
    output). Adjacent complete phone matches remain allowed."""

    def test_ds15_prefix_fragment_fails_closed(self) -> None:
        with self.assertRaises(ScrubFailedError) as caught:
            scrub("29901011234567", SHIPPED)
        # Canonical failure carries only the pattern id, never input text.
        self.assertNotIn("29901011234567", str(caught.exception))
        self.assertEqual(str(caught.exception), "scrub_failed: phone_eg_local")

    def test_suffix_fragment_fails_closed(self) -> None:
        with self.assertRaises(ScrubFailedError):
            scrub("010123456789", SHIPPED)  # valid phone + trailing digit

    def test_leading_uncovered_digit_fails_closed(self) -> None:
        with self.assertRaises(ScrubFailedError):
            scrub("901012345678", SHIPPED)

    def test_valid_complete_egyptian_phone_passes(self) -> None:
        self.assertEqual(scrub("call 01012345678 today", SHIPPED), "call [PHONE] today")
        self.assertEqual(scrub("01012345678", SHIPPED), "[PHONE]")

    def test_two_complete_adjacent_phones_stay_separate(self) -> None:
        self.assertEqual(
            scrub("0101234567801012345678", SHIPPED), "[PHONE][PHONE]"
        )

    def test_labeled_national_id_fully_containing_phone_passes(self) -> None:
        self.assertEqual(scrub("الهوية: 29901011234567", SHIPPED), "[ID]")

    def test_labeled_card_overlap_containment_passes(self) -> None:
        self.assertEqual(scrub("البطاقة: 0101234567890123", SHIPPED), "[CARD]")

    def test_phone_contribution_survives_transitive_merge(self) -> None:
        # Phone match is not the first contributor: the labeled pattern
        # starts earlier and merges with the phone match transitively;
        # the phone flag must survive so fragment neighbors are checked
        # against the MERGED span bounds.
        ps = make_set(
            ("account_labeled", r"account [0-9]{14}", "[ACCOUNT]"),
            ("phone_eg_local", r"01[0-9]{2}(?:[- ]?[0-9]){7}", "[PHONE]"),
        )
        # Merged account+phone span is fully redacted as one unit.
        self.assertEqual(scrub("account 29901011234567", ps), "[ACCOUNT]")

    def test_uncovered_digit_after_transitively_merged_span_fails(self) -> None:
        ps = make_set(
            ("account_labeled", r"account [0-9]{14}", "[ACCOUNT]"),
            ("phone_eg_local", r"01[0-9]{2}(?:[- ]?[0-9]){7}", "[PHONE]"),
        )
        with self.assertRaises(ScrubFailedError):
            scrub("account 299010112345678", ps)  # extra digit past merged end

    def test_unrelated_patterns_unaffected(self) -> None:
        self.assertEqual(scrub("mail me at a@x.com ok", SHIPPED), "mail me at [EMAIL] ok")
        self.assertEqual(scrub("no digits here", SHIPPED), "no digits here")

    def test_known_limitation_no_phone_match_stays_unchanged(self) -> None:
        # Documented gap (Backend-identified, NOT solved by this guard):
        # no phone pattern matches at all, so nothing is redacted.
        self.assertEqual(scrub("29912311234567", SHIPPED), "29912311234567")

    def test_known_limitation_separated_prefix_not_covered(self) -> None:
        # Documented gap: a space separates the prefix digits, so the
        # immediate-neighbor check does not fire. Pinned to make any
        # future behavior change deliberate.
        self.assertEqual(scrub("299 01011234567", SHIPPED), "299 [PHONE]")


if __name__ == "__main__":
    unittest.main()
