"""Daily and inclusive-range trend rebuild orchestration for DE-T-100.

Each day is reconciled before exactly one atomic repository replacement.
A range is processed sequentially by day; it is not one transaction for the
whole range. If a day fails, later days are not processed and earlier
successful days remain committed by their own replacements.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta

from .aggregate import DayAggregation, TrendFact, aggregate_day
from .repository import TrendRepository


class TrendRebuildError(ValueError):
    """A rebuild argument or repository result violates the rebuild contract."""


class ReconciliationError(TrendRebuildError):
    """Fetched facts and direct/category counts do not reconcile."""


def _require_date(value: object, label: str) -> date:
    if type(value) is not date:
        raise TrendRebuildError(f"{label} must be a datetime.date")
    return value


def _materialize_shortener_domains(
    shortener_domains: Iterable[str],
) -> tuple[str, ...]:
    if shortener_domains is None or isinstance(shortener_domains, (str, bytes)):
        raise TrendRebuildError("shortener_domains must be an iterable of strings")
    try:
        return tuple(shortener_domains)
    except TypeError:
        raise TrendRebuildError(
            "shortener_domains must be an iterable of strings"
        ) from None


def _validate_count_value(value: object, label: str, *, allow_zero: bool = True) -> int:
    if type(value) is not int:
        raise ReconciliationError(f"{label} must be an integer")
    if allow_zero:
        if value < 0:
            raise ReconciliationError(f"{label} must be non-negative")
    elif value <= 0:
        raise ReconciliationError(f"{label} must be positive")
    return value


def _validate_aggregation_counts(day: date, aggregation: DayAggregation) -> int:
    if aggregation.day != day:
        raise ReconciliationError("aggregation day must equal the requested day")

    category_total = 0
    for item in aggregation.category_counts:
        if item.day != day:
            raise ReconciliationError("category count day must equal the requested day")
        category_total += _validate_count_value(item.count, "category count")
    for item in aggregation.domain_counts:
        if item.day != day:
            raise ReconciliationError("domain count day must equal the requested day")
        _validate_count_value(item.count, "domain count", allow_zero=False)
    return category_total


def rebuild_day(
    repository: TrendRepository,
    day: date,
    shortener_domains: Iterable[str],
) -> DayAggregation:
    """Reconcile and atomically rebuild exactly one UTC day.

    The fetched iterable is materialized once. No write occurs until the
    direct fact count, fetched fact count, and category-count sum reconcile.
    """

    requested_day = _require_date(day, "day")

    fetched_facts = repository.fetch_facts(requested_day)
    try:
        rows: tuple[TrendFact, ...] = tuple(fetched_facts)
    except TypeError:
        raise TrendRebuildError("fetch_facts(day) must return an iterable") from None

    direct_count = _validate_count_value(
        repository.count_facts(requested_day), "direct fact count"
    )
    aggregation = aggregate_day(requested_day, rows, shortener_domains)
    category_total = _validate_aggregation_counts(requested_day, aggregation)

    fetched_count = len(rows)
    if direct_count != fetched_count:
        raise ReconciliationError(
            "fact count mismatch for "
            f"{requested_day.isoformat()}: direct={direct_count} fetched={fetched_count}"
        )
    if category_total != direct_count:
        raise ReconciliationError(
            "category count mismatch for "
            f"{requested_day.isoformat()}: categories={category_total} direct={direct_count}"
        )

    repository.replace_day(
        requested_day,
        aggregation.category_counts,
        aggregation.domain_counts,
    )
    return aggregation


def rebuild_range(
    repository: TrendRepository,
    from_day: date,
    to_day: date,
    shortener_domains: Iterable[str],
) -> tuple[DayAggregation, ...]:
    """Rebuild an inclusive date range sequentially, one transaction per day."""

    start = _require_date(from_day, "from_day")
    end = _require_date(to_day, "to_day")
    if start > end:
        raise TrendRebuildError("from_day must not be after to_day")

    materialized_shorteners = _materialize_shortener_domains(shortener_domains)

    results: list[DayAggregation] = []
    current = start
    while True:
        results.append(rebuild_day(repository, current, materialized_shorteners))
        if current == end:
            break
        current += timedelta(days=1)
    return tuple(results)


__all__ = [
    "ReconciliationError",
    "TrendRebuildError",
    "rebuild_day",
    "rebuild_range",
]
