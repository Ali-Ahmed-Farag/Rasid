"""Areas 5, 9-13, 15: sort order, offset mapping, BD-90 merge, fail-closed.

Synthetic patterns are used where the contract rules must be observed in
isolation (same-start, equal-length tie-break, transitive overlap). They are
test fixtures only and are never presented as real PII or as a detection
coverage claim.
"""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pii.engine import (  # noqa: E402
    RawMatch,
    ScrubFailedError,
    Span,
    find_raw_matches,
    map_span_to_original,
    merge_matches,
    scrub,
)
from pii.loader import Pattern, PatternSet  # noqa: E402
from pii.normalize import normalize_with_map  # noqa: E402


def make_patterns(*specs: tuple[str, str, str]) -> tuple[Pattern, ...]:
    """Build Pattern objects directly (bypassing file validation)."""
    return tuple(
        Pattern(id=pid, regex=regex, compiled=re.compile(regex), replacement=repl)
        for pid, regex, repl in specs
    )


def make_set(*specs: tuple[str, str, str]) -> PatternSet:
    return PatternSet(version="test", patterns=make_patterns(*specs))


class SortOrderTests(unittest.TestCase):
    def test_pattern_file_order_is_preserved(self) -> None:
        ps = make_set(("a", "x+", "[EMAIL]"), ("b", "y+", "[PHONE]"), ("c", "z+", "[ID]"))
        self.assertEqual([p.id for p in ps.patterns], ["a", "b", "c"])

    def test_matches_sorted_by_start_then_length_then_order(self) -> None:
        patterns = make_patterns(("short", "ab", "[EMAIL]"), ("long", "abcdef", "[PHONE]"))
        matches = find_raw_matches("abcdef", patterns)
        self.assertEqual([(m.start, m.end) for m in matches], [(0, 6), (0, 2)])
        self.assertEqual([m.pattern_id for m in matches], ["long", "short"])

    def test_start_position_dominates_length(self) -> None:
        patterns = make_patterns(("first", "aaaa", "[EMAIL]"), ("second", "bb", "[PHONE]"))
        matches = find_raw_matches("aaaabb", patterns)
        self.assertEqual([(m.start, m.end) for m in matches], [(0, 4), (4, 6)])

    def test_equal_length_tie_breaks_on_pattern_order(self) -> None:
        patterns = make_patterns(
            ("p_first", "[0-9]{3}", "[EMAIL]"),
            ("p_second", "[0-9]{3}", "[PHONE]"),
        )
        matches = find_raw_matches("123", patterns)
        self.assertEqual(len(matches), 2)
        self.assertEqual([m.replacement for m in matches], ["[EMAIL]", "[PHONE]"])
        self.assertEqual([m.pattern_id for m in matches], ["p_first", "p_second"])

    def test_raw_matches_are_gathered_from_every_pattern(self) -> None:
        patterns = make_patterns(("a", "cat", "[EMAIL]"), ("b", "dog", "[PHONE]"))
        matches = find_raw_matches("cat and dog", patterns)
        self.assertEqual([(m.start, m.end) for m in matches], [(0, 3), (8, 11)])


class MergeTests(unittest.TestCase):
    @staticmethod
    def _raw(start: int, end: int, order: int, repl: str, pid: str) -> RawMatch:
        return RawMatch(start=start, end=end, order=order, replacement=repl, pattern_id=pid)

    def test_adjacent_spans_stay_separate(self) -> None:
        spans = merge_matches(
            [self._raw(0, 3, 0, "[EMAIL]", "a"), self._raw(3, 6, 1, "[PHONE]", "b")]
        )
        self.assertEqual(spans, [Span(0, 3, "[EMAIL]"), Span(3, 6, "[PHONE]")])

    def test_touching_only_at_one_character_merges(self) -> None:
        spans = merge_matches(
            [self._raw(0, 4, 0, "[EMAIL]", "a"), self._raw(3, 7, 1, "[PHONE]", "b")]
        )
        self.assertEqual(spans, [Span(0, 7, "[EMAIL]")])

    def test_partial_overlap_merges(self) -> None:
        spans = merge_matches(
            [self._raw(0, 6, 0, "[EMAIL]", "a"), self._raw(4, 10, 1, "[PHONE]", "b")]
        )
        self.assertEqual(spans, [Span(0, 10, "[EMAIL]")])

    def test_transitive_overlap_becomes_one_span(self) -> None:
        spans = merge_matches(
            [
                self._raw(0, 4, 0, "[EMAIL]", "a"),
                self._raw(3, 7, 1, "[PHONE]", "b"),
                self._raw(6, 10, 2, "[ID]", "c"),
            ]
        )
        self.assertEqual(spans, [Span(0, 10, "[EMAIL]")])

    def test_transitive_merge_with_a_gap_in_the_last_pair(self) -> None:
        # A overlaps B, B overlaps C, but A and C do not overlap directly.
        spans = merge_matches(
            [
                self._raw(0, 3, 0, "[EMAIL]", "a"),
                self._raw(2, 6, 1, "[PHONE]", "b"),
                self._raw(5, 9, 2, "[ID]", "c"),
            ]
        )
        self.assertEqual(spans, [Span(0, 9, "[EMAIL]")])

    def test_contained_match_does_not_shrink_the_span(self) -> None:
        spans = merge_matches(
            [self._raw(0, 10, 0, "[EMAIL]", "a"), self._raw(2, 5, 1, "[PHONE]", "b")]
        )
        self.assertEqual(spans, [Span(0, 10, "[EMAIL]")])

    def test_placeholder_is_first_match_in_sort_order(self) -> None:
        # The later-starting match belongs to pattern order 0, but the match
        # that starts first is order 1: the placeholder must follow sort order.
        spans = merge_matches(
            [self._raw(0, 6, 1, "[PHONE]", "b"), self._raw(3, 6, 0, "[EMAIL]", "a")]
        )
        self.assertEqual(spans, [Span(0, 6, "[PHONE]")])

    def test_non_overlapping_group_keeps_each_placeholder(self) -> None:
        spans = merge_matches(
            [
                self._raw(0, 2, 0, "[EMAIL]", "a"),
                self._raw(5, 7, 1, "[PHONE]", "b"),
                self._raw(9, 11, 2, "[ID]", "c"),
            ]
        )
        self.assertEqual([s.replacement for s in spans], ["[EMAIL]", "[PHONE]", "[ID]"])

    def test_merge_is_applied_after_sorting(self) -> None:
        patterns = make_patterns(("a", "abcd", "[EMAIL]"), ("b", "cdef", "[PHONE]"))
        matches = find_raw_matches("abcdef", patterns)
        spans = merge_matches(matches)
        self.assertEqual(spans, [Span(0, 6, "[EMAIL]")])

    def test_placeholder_follows_sort_order_not_file_order(self) -> None:
        patterns = make_patterns(("early_file", "def", "[EMAIL]"), ("late_file", "abcdef", "[PHONE]"))
        matches = find_raw_matches("abcdef", patterns)
        spans = merge_matches(matches)
        self.assertEqual(spans, [Span(0, 6, "[PHONE]")])

    def test_adjacent_matches_stay_separate_end_to_end(self) -> None:
        ps = make_set(("a", "abc", "[EMAIL]"), ("b", "def", "[PHONE]"))
        self.assertEqual(scrub("abcdef", ps), "[EMAIL][PHONE]")

    def test_multiple_separated_matches_keep_the_gap(self) -> None:
        ps = make_set(("a", "abc", "[EMAIL]"), ("b", "def", "[PHONE]"))
        self.assertEqual(scrub("abc--def", ps), "[EMAIL]--[PHONE]")


class OffsetMappingTests(unittest.TestCase):
    def test_span_maps_to_first_and_last_matched_original_char(self) -> None:
        text = "X٠١٢Y"
        norm, origins = normalize_with_map(text)
        self.assertEqual(norm, "X012Y")
        span = Span(1, 4, "[ID]")
        start, end = map_span_to_original(span, origins)
        self.assertEqual(text[start:end], "٠١٢")

    def test_original_characters_outside_spans_are_preserved(self) -> None:
        ps = make_set(("digits", "[0-9]{4}", "[ID]"))
        text = "رقم 1234 منتهٍ"
        self.assertEqual(scrub(text, ps), "رقم [ID] منتهٍ")

    def test_diacritic_before_the_match_is_preserved(self) -> None:
        ps = make_set(("digits", "[0-9]{4}", "[ID]"))
        text = "\u064e1234"
        self.assertEqual(scrub(text, ps), "\u064e[ID]")

    def test_diacritic_inside_the_span_is_removed_with_it(self) -> None:
        ps = make_set(("digits", "[0-9]{8}", "[ID]"))
        text = "1234\u06525678"
        self.assertEqual(scrub(text, ps), "[ID]")

    def test_tatweel_inside_the_span_is_removed_with_it(self) -> None:
        ps = make_set(("digits", "[0-9]{8}", "[ID]"))
        text = "1234\u06405678"
        self.assertEqual(scrub(text, ps), "[ID]")

    def test_tatweel_between_adjacent_spans_survives_in_the_gap(self) -> None:
        ps = make_set(("digits", "[0-9]{3}", "[ID]"))
        text = "123\u0640456"
        # The tatweel is removed for detection, so the two runs become adjacent
        # on the normalized text and stay two spans; the tatweel lies in the
        # original gap between them and must be preserved untouched.
        self.assertEqual(scrub(text, ps), "[ID]\u0640[ID]")

    def test_original_unicode_is_returned_not_normalized_text(self) -> None:
        ps = make_set(("digits", "[0-9]{4}", "[ID]"))
        text = "٠١٢٣-ز"
        out = scrub(text, ps)
        self.assertTrue(out.endswith("-ز"))
        self.assertIn("[ID]", out)
        self.assertNotIn("\u0660", out)

    def test_multiple_spans_mapped_independently(self) -> None:
        ps = make_set(("digits", "[0-9]{3}", "[ID]"))
        text = "123 و 456"
        self.assertEqual(scrub(text, ps), "[ID] و [ID]")

    def test_empty_input(self) -> None:
        ps = make_set(("a", "x+", "[ID]"))
        self.assertEqual(scrub("", ps), "")

    def test_input_without_matches_is_returned_verbatim(self) -> None:
        ps = make_set(("a", "x+", "[ID]"))
        text = "لا يوجد شيء هنا"
        self.assertEqual(scrub(text, ps), text)


class ZeroLengthRuntimeTests(unittest.TestCase):
    def test_zero_length_match_fails_closed(self) -> None:
        # Built directly: the loader would reject this pattern (BD-93).
        pattern = Pattern(
            id="zero", regex="a*", compiled=re.compile("a*"), replacement="[ID]"
        )
        with self.assertRaises(ScrubFailedError) as ctx:
            find_raw_matches("bbb", (pattern,))
        self.assertEqual(ctx.exception.pattern_id, "zero")

    def test_zero_length_match_on_empty_text_fails_closed(self) -> None:
        pattern = Pattern(
            id="zero", regex="a*", compiled=re.compile("a*"), replacement="[ID]"
        )
        with self.assertRaises(ScrubFailedError):
            find_raw_matches("", (pattern,))

    def test_scrub_fails_closed_rather_than_partially_redacting(self) -> None:
        pattern = Pattern(
            id="zero", regex="a*", compiled=re.compile("a*"), replacement="[ID]"
        )
        ps = PatternSet(version="test", patterns=(pattern,))
        with self.assertRaises(ScrubFailedError):
            scrub("PII 01012345678", ps)

    def test_message_carries_the_pattern_id_only(self) -> None:
        pattern = Pattern(
            id="zero", regex="a*", compiled=re.compile("a*"), replacement="[ID]"
        )
        with self.assertRaises(ScrubFailedError) as ctx:
            find_raw_matches("abc", (pattern,))
        self.assertEqual(ctx.exception.pattern_id, "zero")
        self.assertIn("zero", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
