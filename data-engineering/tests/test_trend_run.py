"""DE-T-100 run-evidence tests with an in-memory fake repository only."""

from __future__ import annotations

import sys
import unittest
from dataclasses import FrozenInstanceError, fields
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from trends.aggregate import TrendFact  # noqa: E402
from trends.run import (  # noqa: E402
    TrendRunError,
    run_trend_rebuild,
    shortener_version_changed,
)
from trends.shorteners import ShortenerRegistry  # noqa: E402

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


def registry(
    version: str = "shorteners.v1",
    domains: frozenset[str] = frozenset({"short.example"}),
) -> ShortenerRegistry:
    return ShortenerRegistry(version=version, domains=domains)


class FakeRepositoryError(RuntimeError):
    """Simulated replacement failure raised by the local fake repository."""


class FakeTrendRepository:
    """Minimal in-memory repository for run-wrapper tests."""

    def __init__(
        self,
        facts_by_day: dict[date, tuple[TrendFact, ...]] | None = None,
        *,
        fail_on_day: date | None = None,
    ) -> None:
        self._facts = {
            day: tuple(rows) for day, rows in (facts_by_day or {}).items()
        }
        self._fail_on_day = fail_on_day
        self.fetch_calls: list[date] = []
        self.count_calls: list[date] = []
        self.replace_attempts: list[date] = []
        self.successful_replace_days: list[date] = []

    def fetch_facts(self, day: date):
        self.fetch_calls.append(day)
        return self._facts.get(day, ())

    def count_facts(self, day: date) -> int:
        self.count_calls.append(day)
        return len(self._facts.get(day, ()))

    def replace_day(self, day: date, category_counts, domain_counts) -> None:
        self.replace_attempts.append(day)
        tuple(category_counts)
        if day == self._fail_on_day:
            raise FakeRepositoryError("simulated replacement failure")
        tuple(domain_counts)
        self.successful_replace_days.append(day)


class RunEvidenceTests(unittest.TestCase):
    def test_shortener_version_is_recorded_in_every_successful_run(self) -> None:
        facts = {DAY: (fact(verdict="Suspicious", domain="example.com"),)}

        for version in ("shorteners.v1", "shorteners.v2"):
            with self.subTest(version=version):
                result = run_trend_rebuild(
                    FakeTrendRepository(facts),
                    DAY,
                    DAY,
                    registry(version=version),
                )
                self.assertEqual(result.shortener_version, version)

    def test_correct_aggregation_summary_counts(self) -> None:
        repository = FakeTrendRepository(
            {
                DAY: (
                    fact(verdict="Suspicious", domain="example.com"),
                    fact(category="Normal", verdict="Safe", domain="ignored.example"),
                    fact(category=None, verdict="Unsure"),
                    fact(verdict="Dangerous", domain="short.example"),
                )
            }
        )

        result = run_trend_rebuild(repository, DAY, DAY, registry())

        self.assertEqual(result.from_day, DAY)
        self.assertEqual(result.to_day, DAY)
        self.assertEqual(result.completed_days, (DAY,))
        self.assertEqual(len(result.day_summaries), 1)
        summary = result.day_summaries[0]
        self.assertEqual(summary.day, DAY)
        self.assertEqual(summary.source_count, 4)
        self.assertEqual(summary.category_row_count, 3)
        self.assertEqual(summary.domain_row_count, 1)
        self.assertEqual(result.total_source_count, 4)
        self.assertEqual(result.total_category_row_count, 3)
        self.assertEqual(result.total_domain_row_count, 1)

    def test_inclusive_date_range_is_reported(self) -> None:
        repository = FakeTrendRepository(
            {
                DAY: (fact(day=DAY, verdict="Suspicious", domain="a.example"),),
                NEXT_DAY: (fact(day=NEXT_DAY, category="Normal"),),
                DAY_AFTER_NEXT: (
                    fact(
                        day=DAY_AFTER_NEXT,
                        verdict="Dangerous",
                        domain="b.example",
                    ),
                ),
            }
        )

        result = run_trend_rebuild(repository, DAY, DAY_AFTER_NEXT, registry())

        self.assertEqual(
            result.completed_days,
            (DAY, NEXT_DAY, DAY_AFTER_NEXT),
        )
        self.assertEqual(
            [summary.day for summary in result.day_summaries],
            [DAY, NEXT_DAY, DAY_AFTER_NEXT],
        )
        self.assertEqual(result.total_source_count, 3)
        self.assertEqual(result.total_category_row_count, 3)
        self.assertEqual(result.total_domain_row_count, 2)
        self.assertEqual(
            repository.successful_replace_days,
            [DAY, NEXT_DAY, DAY_AFTER_NEXT],
        )

    def test_failure_produces_no_successful_run_evidence(self) -> None:
        repository = FakeTrendRepository(
            {
                DAY: (fact(day=DAY, verdict="Suspicious", domain="hiddenlabel.example"),),
                NEXT_DAY: (
                    fact(day=NEXT_DAY, verdict="Dangerous", domain="hiddenlabel.example"),
                ),
                DAY_AFTER_NEXT: (
                    fact(
                        day=DAY_AFTER_NEXT,
                        verdict="Suspicious",
                        domain="hiddenlabel.example",
                    ),
                ),
            },
            fail_on_day=NEXT_DAY,
        )

        with self.assertRaises(TrendRunError) as caught:
            run_trend_rebuild(repository, DAY, DAY_AFTER_NEXT, registry())

        self.assertNotIn("hiddenlabel.example", str(caught.exception))
        self.assertEqual(repository.successful_replace_days, [DAY])
        self.assertEqual(repository.replace_attempts, [DAY, NEXT_DAY])

    def test_run_summary_contains_no_domain_names_or_fact_content(self) -> None:
        repository = FakeTrendRepository(
            {
                DAY: (
                    fact(verdict="Suspicious", domain="hiddenlabel.example"),
                    fact(category="Normal", verdict="Dangerous", domain="otherlabel.example"),
                )
            }
        )

        result = run_trend_rebuild(repository, DAY, DAY, registry())

        evidence_text = repr(result)
        self.assertNotIn("hiddenlabel.example", evidence_text)
        self.assertNotIn("otherlabel.example", evidence_text)
        forbidden_field_names = {
            "domain",
            "domains",
            "fact",
            "facts",
            "user_id",
            "scan_id",
            "identity",
        }
        self.assertTrue(
            forbidden_field_names.isdisjoint(
                {item.name for item in fields(result)}
            )
        )
        self.assertTrue(
            forbidden_field_names.isdisjoint(
                {item.name for item in fields(result.day_summaries[0])}
            )
        )

    def test_result_structures_are_immutable(self) -> None:
        repository = FakeTrendRepository({DAY: (fact(),)})
        result = run_trend_rebuild(repository, DAY, DAY, registry())

        with self.assertRaises(FrozenInstanceError):
            result.shortener_version = "shorteners.v99"  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            result.day_summaries[0].source_count = 99  # type: ignore[misc]
        self.assertIsInstance(result.completed_days, tuple)
        self.assertIsInstance(result.day_summaries, tuple)


class ShortenerVersionChangeTests(unittest.TestCase):
    def test_unchanged_version_is_detected(self) -> None:
        self.assertFalse(
            shortener_version_changed("shorteners.v1", "shorteners.v1")
        )
        self.assertFalse(
            shortener_version_changed(registry("shorteners.v2"), "shorteners.v2")
        )

    def test_changed_version_is_detected(self) -> None:
        self.assertTrue(
            shortener_version_changed("shorteners.v2", "shorteners.v1")
        )
        self.assertTrue(
            shortener_version_changed(
                registry("shorteners.v3"),
                registry("shorteners.v1"),
            )
        )


if __name__ == "__main__":
    unittest.main()
