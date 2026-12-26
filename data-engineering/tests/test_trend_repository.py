"""DE-T-100 repository/rebuild tests using an in-memory fake only.

The fake repository models snapshot rollback explicitly. These tests prove
the orchestration contract against the fake; they do not prove real SQL
Server transactional behavior.
"""

from __future__ import annotations

import sys
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import trends.rebuild as rebuild_module  # noqa: E402
from trends.aggregate import (  # noqa: E402
    CategoryCount,
    DayAggregation,
    DomainCount,
    TrendFact,
)
from trends.rebuild import (  # noqa: E402
    ReconciliationError,
    TrendRebuildError,
    rebuild_day,
    rebuild_range,
)

DAY = date(2026, 12, 26)
NEXT_DAY = DAY + timedelta(days=1)
DAY_AFTER_NEXT = DAY + timedelta(days=2)


def fact(
    day: date = DAY,
    category: str | None = "Scam",
    verdict: str = "Safe",
    domain: str | None = None,
) -> TrendFact:
    return TrendFact(day=day, category=category, verdict=verdict, domain=domain)


class FakeRepositoryError(RuntimeError):
    """Simulated replacement failure raised by the fake repository."""


class FakeTrendRepository:
    """In-memory repository with explicit snapshot/rollback semantics."""

    def __init__(
        self,
        facts_by_day: dict[date, tuple[TrendFact, ...]] | None = None,
        *,
        count_overrides: dict[object, object] | None = None,
        fail_on_day: date | None = None,
    ) -> None:
        self._facts: dict[date, tuple[TrendFact, ...]] = {
            day: tuple(rows) for day, rows in (facts_by_day or {}).items()
        }
        self._count_overrides = dict(count_overrides or {})
        self._fail_on_day = fail_on_day
        self._categories: dict[date, tuple[CategoryCount, ...]] = {}
        self._domains: dict[date, tuple[DomainCount, ...]] = {}
        self.fetch_calls: list[date] = []
        self.count_calls: list[date] = []
        self.replace_attempts: list[date] = []
        self.successful_replace_days: list[date] = []

    def seed_aggregates(
        self,
        day: date,
        category_counts: tuple[CategoryCount, ...],
        domain_counts: tuple[DomainCount, ...],
    ) -> None:
        self._categories[day] = tuple(category_counts)
        self._domains[day] = tuple(domain_counts)

    def fetch_facts(self, day: date):
        self.fetch_calls.append(day)
        return self._facts.get(day, ())

    def count_facts(self, day: date):
        self.count_calls.append(day)
        if day in self._count_overrides:
            return self._count_overrides[day]
        return len(self._facts.get(day, ()))

    def replace_day(self, day: date, category_counts, domain_counts) -> None:
        self.replace_attempts.append(day)
        had_categories = day in self._categories
        had_domains = day in self._domains
        old_categories = self._categories.get(day, ())
        old_domains = self._domains.get(day, ())

        try:
            # Category replacement begins first, mirroring the required
            # delete/insert order closely enough for a rollback exercise.
            self._categories[day] = tuple(category_counts)
            if day == self._fail_on_day:
                raise FakeRepositoryError("simulated failure after category replacement")
            self._domains[day] = tuple(domain_counts)
        except Exception:
            if had_categories:
                self._categories[day] = old_categories
            else:
                self._categories.pop(day, None)
            if had_domains:
                self._domains[day] = old_domains
            else:
                self._domains.pop(day, None)
            raise

        self.successful_replace_days.append(day)

    def stored_categories(self, day: date) -> tuple[CategoryCount, ...]:
        return self._categories.get(day, ())

    def stored_domains(self, day: date) -> tuple[DomainCount, ...]:
        return self._domains.get(day, ())


def old_aggregates(day: date):
    return (
        (CategoryCount(day, "Normal", 7),),
        (DomainCount(day, "old.example", 3),),
    )


class DailyRebuildTests(unittest.TestCase):
    def test_successful_daily_rebuild_writes_reconciled_results_once(self) -> None:
        facts = (
            fact(verdict="Suspicious", domain="example.com"),
            fact(category="Normal", verdict="Safe", domain="ignored.example"),
            fact(category=None, verdict="Unsure"),
            fact(verdict="Dangerous", domain="short.example"),
        )
        repository = FakeTrendRepository({DAY: facts})

        result = rebuild_day(repository, DAY, {"short.example"})

        expected_categories = (
            CategoryCount(DAY, "Scam", 2),
            CategoryCount(DAY, "Normal", 1),
            CategoryCount(DAY, None, 1),
        )
        expected_domains = (DomainCount(DAY, "example.com", 1),)
        self.assertEqual(result.category_counts, expected_categories)
        self.assertEqual(result.domain_counts, expected_domains)
        self.assertEqual(repository.stored_categories(DAY), expected_categories)
        self.assertEqual(repository.stored_domains(DAY), expected_domains)
        self.assertEqual(repository.replace_attempts, [DAY])
        self.assertEqual(repository.successful_replace_days, [DAY])

    def test_direct_count_mismatch_prevents_any_write(self) -> None:
        repository = FakeTrendRepository(
            {DAY: (fact(), fact(category="Normal"))},
            count_overrides={DAY: 3},
        )
        repository.seed_aggregates(DAY, *old_aggregates(DAY))

        with self.assertRaises(ReconciliationError):
            rebuild_day(repository, DAY, set())

        self.assertEqual(repository.replace_attempts, [])
        self.assertEqual(repository.stored_categories(DAY), old_aggregates(DAY)[0])
        self.assertEqual(repository.stored_domains(DAY), old_aggregates(DAY)[1])

    def test_invalid_direct_count_prevents_any_write(self) -> None:
        for bad_count in (-1, "2", True):
            with self.subTest(bad_count=bad_count):
                repository = FakeTrendRepository(
                    {DAY: (fact(),)},
                    count_overrides={DAY: bad_count},
                )
                with self.assertRaises(ReconciliationError):
                    rebuild_day(repository, DAY, set())
                self.assertEqual(repository.replace_attempts, [])

    def test_category_reconciliation_mismatch_prevents_any_write(self) -> None:
        repository = FakeTrendRepository({DAY: (fact(), fact(category="Normal"))})
        repository.seed_aggregates(DAY, *old_aggregates(DAY))

        def bogus_aggregate(day, facts, shortener_domains):
            return DayAggregation(
                day=day,
                source_count=len(tuple(facts)),
                category_counts=(CategoryCount(day, "Scam", 999),),
                domain_counts=(),
            )

        with patch.object(rebuild_module, "aggregate_day", bogus_aggregate):
            with self.assertRaises(ReconciliationError):
                rebuild_day(repository, DAY, set())

        self.assertEqual(repository.replace_attempts, [])
        self.assertEqual(repository.stored_categories(DAY), old_aggregates(DAY)[0])
        self.assertEqual(repository.stored_domains(DAY), old_aggregates(DAY)[1])

    def test_idempotent_rebuild_has_identical_stored_results_without_duplicates(self) -> None:
        repository = FakeTrendRepository(
            {
                DAY: (
                    fact(verdict="Suspicious", domain="example.com"),
                    fact(verdict="Dangerous", domain="example.com"),
                )
            }
        )

        first = rebuild_day(repository, DAY, set())
        first_categories = repository.stored_categories(DAY)
        first_domains = repository.stored_domains(DAY)
        second = rebuild_day(repository, DAY, set())

        self.assertEqual(first, second)
        self.assertEqual(repository.stored_categories(DAY), first_categories)
        self.assertEqual(repository.stored_domains(DAY), first_domains)
        self.assertEqual(repository.successful_replace_days, [DAY, DAY])

    def test_rollback_preserves_both_old_datasets_after_category_replacement_begins(self) -> None:
        repository = FakeTrendRepository(
            {DAY: (fact(verdict="Suspicious", domain="new.example"),)},
            fail_on_day=DAY,
        )
        repository.seed_aggregates(DAY, *old_aggregates(DAY))

        with self.assertRaises(FakeRepositoryError):
            rebuild_day(repository, DAY, set())

        self.assertEqual(repository.replace_attempts, [DAY])
        self.assertEqual(repository.successful_replace_days, [])
        self.assertEqual(repository.stored_categories(DAY), old_aggregates(DAY)[0])
        self.assertEqual(repository.stored_domains(DAY), old_aggregates(DAY)[1])


class RangeRebuildTests(unittest.TestCase):
    def test_inclusive_range_boundaries_and_one_replacement_per_day(self) -> None:
        repository = FakeTrendRepository(
            {
                DAY: (fact(day=DAY, verdict="Suspicious", domain="a.example"),),
                NEXT_DAY: (fact(day=NEXT_DAY, category="Normal"),),
                DAY_AFTER_NEXT: (
                    fact(day=DAY_AFTER_NEXT, category=None, verdict="Unsure"),
                ),
            }
        )

        results = rebuild_range(repository, DAY, DAY_AFTER_NEXT, set())

        self.assertEqual(
            [item.day for item in results],
            [DAY, NEXT_DAY, DAY_AFTER_NEXT],
        )
        self.assertEqual(
            repository.successful_replace_days,
            [DAY, NEXT_DAY, DAY_AFTER_NEXT],
        )
        self.assertEqual(
            repository.stored_domains(DAY),
            (DomainCount(DAY, "a.example", 1),),
        )
        self.assertEqual(
            repository.stored_categories(NEXT_DAY),
            (CategoryCount(NEXT_DAY, "Normal", 1),),
        )
        self.assertEqual(
            repository.stored_categories(DAY_AFTER_NEXT),
            (CategoryCount(DAY_AFTER_NEXT, None, 1),),
        )

    def test_failure_stops_subsequent_days_and_keeps_earlier_day_committed(self) -> None:
        repository = FakeTrendRepository(
            {
                DAY: (fact(day=DAY, verdict="Suspicious", domain="a.example"),),
                NEXT_DAY: (fact(day=NEXT_DAY, verdict="Dangerous", domain="b.example"),),
                DAY_AFTER_NEXT: (
                    fact(day=DAY_AFTER_NEXT, verdict="Suspicious", domain="c.example"),
                ),
            },
            fail_on_day=NEXT_DAY,
        )
        repository.seed_aggregates(NEXT_DAY, *old_aggregates(NEXT_DAY))

        with self.assertRaises(FakeRepositoryError):
            rebuild_range(repository, DAY, DAY_AFTER_NEXT, set())

        self.assertEqual(repository.replace_attempts, [DAY, NEXT_DAY])
        self.assertEqual(repository.successful_replace_days, [DAY])
        self.assertEqual(
            repository.stored_domains(DAY),
            (DomainCount(DAY, "a.example", 1),),
        )
        self.assertEqual(
            repository.stored_categories(NEXT_DAY),
            old_aggregates(NEXT_DAY)[0],
        )
        self.assertEqual(repository.stored_categories(DAY_AFTER_NEXT), ())
        self.assertEqual(repository.stored_domains(DAY_AFTER_NEXT), ())

    def test_invalid_date_range_is_rejected_before_any_repository_call(self) -> None:
        repository = FakeTrendRepository({DAY: (fact(),)})

        with self.assertRaises(TrendRebuildError):
            rebuild_range(repository, NEXT_DAY, DAY, set())
        with self.assertRaises(TrendRebuildError):
            rebuild_range(repository, datetime(2026, 12, 26), DAY, set())  # type: ignore[arg-type]
        with self.assertRaises(TrendRebuildError):
            rebuild_range(repository, DAY, "2026-12-28", set())  # type: ignore[arg-type]

        self.assertEqual(repository.fetch_calls, [])
        self.assertEqual(repository.count_calls, [])
        self.assertEqual(repository.replace_attempts, [])

    def test_one_shot_shortener_generator_works_across_multiple_days(self) -> None:
        repository = FakeTrendRepository(
            {
                DAY: (fact(day=DAY, verdict="Suspicious", domain="short.example"),),
                NEXT_DAY: (fact(day=NEXT_DAY, verdict="Dangerous", domain="short.example"),),
                DAY_AFTER_NEXT: (
                    fact(day=DAY_AFTER_NEXT, verdict="Suspicious", domain="keep.example"),
                ),
            }
        )
        shorteners = (item for item in ["short.example"])

        results = rebuild_range(repository, DAY, DAY_AFTER_NEXT, shorteners)

        self.assertEqual([item.domain_counts for item in results[:2]], [(), ()])
        self.assertEqual(
            results[2].domain_counts,
            (DomainCount(DAY_AFTER_NEXT, "keep.example", 1),),
        )
        self.assertEqual(
            repository.successful_replace_days,
            [DAY, NEXT_DAY, DAY_AFTER_NEXT],
        )


if __name__ == "__main__":
    unittest.main()
