"""DE-T-100: pure daily trend aggregation with synthetic facts only."""

from __future__ import annotations

import sys
import unittest
from dataclasses import FrozenInstanceError
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from trends.aggregate import (  # noqa: E402
    CategoryCount,
    DomainCount,
    TrendAggregationError,
    TrendFact,
    aggregate_day,
)

DAY = date(2026, 12, 26)
OTHER_DAY = date(2026, 12, 27)


def fact(
    category: str | None = "Scam",
    verdict: str = "Safe",
    domain: str | None = None,
    day: date = DAY,
) -> TrendFact:
    return TrendFact(day=day, category=category, verdict=verdict, domain=domain)


class OneShotIterable:
    """Iterable test double that fails if it is iterated more than once."""

    def __init__(self, items):
        self._items = tuple(items)
        self.iterations = 0

    def __iter__(self):
        self.iterations += 1
        if self.iterations > 1:
            raise AssertionError("iterable was consumed more than once")
        return iter(self._items)


class CategoryAggregationTests(unittest.TestCase):
    def test_every_supported_category_is_counted_and_ordered(self) -> None:
        result = aggregate_day(
            DAY,
            [
                fact(category="Normal"),
                fact(category=None, verdict="Unsure"),
                fact(category="Scam"),
                fact(category="Misinformation"),
                fact(category="Scam", verdict="Dangerous"),
            ],
            set(),
        )

        self.assertEqual(
            result.category_counts,
            (
                CategoryCount(DAY, "Scam", 2),
                CategoryCount(DAY, "Misinformation", 1),
                CategoryCount(DAY, "Normal", 1),
                CategoryCount(DAY, None, 1),
            ),
        )
        self.assertEqual(result.source_count, 5)

    def test_null_category_with_unsure_is_included(self) -> None:
        result = aggregate_day(DAY, [fact(category=None, verdict="Unsure")], set())

        self.assertEqual(result.category_counts, (CategoryCount(DAY, None, 1),))

    def test_null_category_with_other_verdicts_is_rejected(self) -> None:
        for verdict in ("Safe", "Suspicious", "Dangerous"):
            with self.subTest(verdict=verdict):
                with self.assertRaises(TrendAggregationError):
                    aggregate_day(DAY, [fact(category=None, verdict=verdict)], set())

    def test_multiple_facts_are_grouped(self) -> None:
        result = aggregate_day(
            DAY,
            [fact(category="Normal")] * 3 + [fact(category="Scam")] * 2,
            set(),
        )

        self.assertEqual(
            result.category_counts,
            (CategoryCount(DAY, "Scam", 2), CategoryCount(DAY, "Normal", 3)),
        )


class DomainAggregationTests(unittest.TestCase):
    def test_suspicious_and_dangerous_domains_are_included_and_grouped(self) -> None:
        result = aggregate_day(
            DAY,
            [
                fact(verdict="Suspicious", domain="example.com"),
                fact(verdict="Dangerous", domain="example.com"),
                fact(verdict="Dangerous", domain="other.example"),
            ],
            set(),
        )

        self.assertEqual(
            result.domain_counts,
            (
                DomainCount(DAY, "example.com", 2),
                DomainCount(DAY, "other.example", 1),
            ),
        )

    def test_safe_and_unsure_domains_are_excluded(self) -> None:
        result = aggregate_day(
            DAY,
            [
                fact(verdict="Safe", domain="safe.example"),
                fact(category=None, verdict="Unsure", domain="unsure.example"),
            ],
            set(),
        )

        self.assertEqual(result.domain_counts, ())
        self.assertEqual(result.source_count, 2)

    def test_null_and_empty_domains_are_ignored(self) -> None:
        result = aggregate_day(
            DAY,
            [
                fact(verdict="Suspicious", domain=None),
                fact(verdict="Dangerous", domain=""),
                fact(verdict="Suspicious", domain="   "),
            ],
            set(),
        )

        self.assertEqual(result.domain_counts, ())
        self.assertEqual(result.source_count, 3)

    def test_shortener_exclusion_is_case_insensitive(self) -> None:
        result = aggregate_day(
            DAY,
            [
                fact(verdict="Suspicious", domain="SHORT.example"),
                fact(verdict="Dangerous", domain="keep.example"),
            ],
            {"Short.Example"},
        )

        self.assertEqual(result.domain_counts, (DomainCount(DAY, "keep.example", 1),))

    def test_domain_grouping_normalizes_case(self) -> None:
        result = aggregate_day(
            DAY,
            [
                fact(verdict="Suspicious", domain="Example.COM"),
                fact(verdict="Dangerous", domain="example.com"),
            ],
            set(),
        )

        self.assertEqual(result.domain_counts, (DomainCount(DAY, "example.com", 2),))

    def test_domain_output_is_deterministically_ordered_and_positive(self) -> None:
        result = aggregate_day(
            DAY,
            [
                fact(verdict="Suspicious", domain="z.example"),
                fact(verdict="Dangerous", domain="a.example"),
                fact(verdict="Suspicious", domain="m.example"),
            ],
            set(),
        )

        self.assertEqual(
            [item.domain for item in result.domain_counts],
            ["a.example", "m.example", "z.example"],
        )
        self.assertTrue(all(item.count > 0 for item in result.domain_counts))


class ValidationAndShapeTests(unittest.TestCase):
    def test_wrong_day_is_rejected(self) -> None:
        with self.assertRaises(TrendAggregationError):
            aggregate_day(DAY, [fact(day=OTHER_DAY)], set())

    def test_unknown_category_is_rejected(self) -> None:
        with self.assertRaises(TrendAggregationError):
            aggregate_day(DAY, [fact(category="Unknown")], set())

    def test_unknown_verdict_is_rejected(self) -> None:
        with self.assertRaises(TrendAggregationError):
            aggregate_day(DAY, [fact(verdict="Unknown")], set())

    def test_unhashable_category_value_is_rejected_cleanly(self) -> None:
        bad = TrendFact(day=DAY, category=["Scam"], verdict="Safe", domain=None)  # type: ignore[arg-type]
        with self.assertRaises(TrendAggregationError):
            aggregate_day(DAY, [bad], set())

    def test_empty_input_produces_empty_aggregation(self) -> None:
        result = aggregate_day(DAY, [], {"short.example"})

        self.assertEqual(result.day, DAY)
        self.assertEqual(result.source_count, 0)
        self.assertEqual(result.category_counts, ())
        self.assertEqual(result.domain_counts, ())

    def test_result_structures_are_immutable(self) -> None:
        source = fact(verdict="Suspicious", domain="example.com")
        result = aggregate_day(DAY, [source], set())

        with self.assertRaises(FrozenInstanceError):
            source.verdict = "Safe"  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            result.source_count = 99  # type: ignore[misc]
        self.assertIsInstance(result.category_counts, tuple)
        self.assertIsInstance(result.domain_counts, tuple)

    def test_inputs_are_not_mutated(self) -> None:
        facts = [fact(verdict="Suspicious", domain="SHORT.example")]
        shorteners = {"short.example"}
        facts_before = list(facts)
        shorteners_before = set(shorteners)

        aggregate_day(DAY, facts, shorteners)

        self.assertEqual(facts, facts_before)
        self.assertEqual(shorteners, shorteners_before)

    def test_shortener_collection_must_not_be_a_single_string(self) -> None:
        with self.assertRaises(TrendAggregationError):
            aggregate_day(DAY, [], "short.example")  # type: ignore[arg-type]


class InputContractTests(unittest.TestCase):
    def test_one_shot_fact_iterable_is_consumed_once(self) -> None:
        facts = OneShotIterable(
            [
                fact(verdict="Suspicious", domain="example.com"),
                fact(category="Normal"),
            ]
        )

        result = aggregate_day(DAY, facts, set())

        self.assertEqual(facts.iterations, 1)
        self.assertEqual(result.source_count, 2)
        self.assertEqual(result.domain_counts, (DomainCount(DAY, "example.com", 1),))

    def test_one_shot_shortener_iterable_is_consumed_once(self) -> None:
        shorteners = OneShotIterable(["short.example"])

        result = aggregate_day(
            DAY,
            [fact(verdict="Suspicious", domain="short.example")],
            shorteners,
        )

        self.assertEqual(shorteners.iterations, 1)
        self.assertEqual(result.domain_counts, ())

    def test_none_and_non_iterable_shortener_inputs_are_rejected(self) -> None:
        for bad_input in (None, 123, object()):
            with self.subTest(bad_input=type(bad_input).__name__):
                with self.assertRaises(TrendAggregationError):
                    aggregate_day(DAY, [], bad_input)  # type: ignore[arg-type]

    def test_non_string_shortener_entries_are_rejected(self) -> None:
        for entries in ({123}, {None}, {b"short.example"}):
            with self.subTest(entries=entries):
                with self.assertRaises(TrendAggregationError):
                    aggregate_day(DAY, [], entries)  # type: ignore[arg-type]

    def test_invalid_fact_entry_types_are_rejected(self) -> None:
        bad_entries = (
            "not-a-fact",
            None,
            123,
            {"day": DAY, "category": "Scam", "verdict": "Safe", "domain": None},
        )
        for entry in bad_entries:
            with self.subTest(entry_type=type(entry).__name__):
                with self.assertRaises(TrendAggregationError):
                    aggregate_day(DAY, [entry], set())  # type: ignore[list-item]

    def test_invalid_domain_types_are_rejected(self) -> None:
        for domain in (123, b"example.com", ["example.com"]):
            with self.subTest(domain_type=type(domain).__name__):
                bad = TrendFact(day=DAY, category="Scam", verdict="Suspicious", domain=domain)  # type: ignore[arg-type]
                with self.assertRaises(TrendAggregationError):
                    aggregate_day(DAY, [bad], set())

    def test_dangerous_shortener_is_explicitly_excluded(self) -> None:
        result = aggregate_day(
            DAY,
            [fact(verdict="Dangerous", domain="short.example")],
            {"short.example"},
        )

        self.assertEqual(result.category_counts, (CategoryCount(DAY, "Scam", 1),))
        self.assertEqual(result.domain_counts, ())

    def test_shuffled_fact_input_produces_identical_output(self) -> None:
        facts = [
            fact(category="Normal", verdict="Suspicious", domain="z.example"),
            fact(category="Scam", verdict="Dangerous", domain="a.example"),
            fact(category=None, verdict="Unsure"),
            fact(category="Misinformation", verdict="Safe", domain="ignored.example"),
            fact(category="Scam", verdict="Suspicious", domain="a.example"),
        ]

        self.assertEqual(
            aggregate_day(DAY, facts, set()),
            aggregate_day(DAY, list(reversed(facts)), set()),
        )

    def test_datetime_day_is_rejected(self) -> None:
        moment = datetime(2026, 12, 26, 12, 0)

        with self.subTest(target="requested day"):
            with self.assertRaises(TrendAggregationError):
                aggregate_day(moment, [], set())  # type: ignore[arg-type]

        with self.subTest(target="fact day"):
            bad = TrendFact(day=moment, category="Scam", verdict="Safe", domain=None)  # type: ignore[arg-type]
            with self.assertRaises(TrendAggregationError):
                aggregate_day(DAY, [bad], set())


if __name__ == "__main__":
    unittest.main()
