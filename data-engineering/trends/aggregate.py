"""Pure DE-T-100 daily trend aggregation.

This module is deliberately independent of SQL Server, the filesystem,
environment variables, Prefect, and network access. Callers supply the
facts for one UTC day and the explicitly excluded shortener domains.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

CATEGORY_ORDER: tuple[str | None, ...] = ("Scam", "Misinformation", "Normal", None)
_SUPPORTED_CATEGORIES = frozenset({"Scam", "Misinformation", "Normal"})
_SUPPORTED_VERDICTS = frozenset({"Safe", "Suspicious", "Dangerous", "Unsure"})
_DOMAIN_VERDICTS = frozenset({"Suspicious", "Dangerous"})


class TrendAggregationError(ValueError):
    """A fact, day, or shortener input violates the aggregation contract."""


@dataclass(frozen=True)
class TrendFact:
    """One anonymous completed-scan fact supplied by the caller."""

    day: date
    category: str | None
    verdict: str
    domain: str | None


@dataclass(frozen=True)
class CategoryCount:
    """Number of facts for one day/category pair."""

    day: date
    category: str | None
    count: int


@dataclass(frozen=True)
class DomainCount:
    """Positive domain count for one day/domain pair."""

    day: date
    domain: str
    count: int


@dataclass(frozen=True)
class DayAggregation:
    """Immutable aggregation result for one UTC day."""

    day: date
    source_count: int
    category_counts: tuple[CategoryCount, ...]
    domain_counts: tuple[DomainCount, ...]


def _require_date(value: object, label: str) -> date:
    if type(value) is not date:
        raise TrendAggregationError(f"{label} must be a datetime.date")
    return value


def _normalize_shortener_domains(shortener_domains: Iterable[str]) -> frozenset[str]:
    if shortener_domains is None or isinstance(shortener_domains, (str, bytes)):
        raise TrendAggregationError("shortener_domains must be an iterable of strings")
    try:
        iterator = iter(shortener_domains)
    except TypeError:
        raise TrendAggregationError(
            "shortener_domains must be an iterable of strings"
        ) from None

    normalized: set[str] = set()
    for item in iterator:
        if not isinstance(item, str):
            raise TrendAggregationError("shortener_domains entries must be strings")
        value = item.strip().lower()
        if value:
            normalized.add(value)
    return frozenset(normalized)


def _validated_rows(
    day: date, facts: Iterable[TrendFact]
) -> tuple[TrendFact, ...]:
    if facts is None or isinstance(facts, (str, bytes)):
        raise TrendAggregationError("facts must be an iterable of TrendFact values")
    try:
        rows = tuple(facts)
    except TypeError:
        raise TrendAggregationError(
            "facts must be an iterable of TrendFact values"
        ) from None

    for row in rows:
        if not isinstance(row, TrendFact):
            raise TrendAggregationError("facts entries must be TrendFact values")
        _require_date(row.day, "fact.day")
        if row.day != day:
            raise TrendAggregationError("fact.day must equal the requested day")

        if row.category is not None and not isinstance(row.category, str):
            raise TrendAggregationError("fact.category must be a string or None")
        if row.category is not None and row.category not in _SUPPORTED_CATEGORIES:
            raise TrendAggregationError("fact.category is not supported")

        if not isinstance(row.verdict, str):
            raise TrendAggregationError("fact.verdict must be a string")
        if row.verdict not in _SUPPORTED_VERDICTS:
            raise TrendAggregationError("fact.verdict is not supported")

        if row.category is None and row.verdict != "Unsure":
            raise TrendAggregationError(
                "fact.category may be None only when fact.verdict is Unsure"
            )

        if row.domain is not None and not isinstance(row.domain, str):
            raise TrendAggregationError("fact.domain must be a string or None")

    return rows


def aggregate_day(
    day: date,
    facts: Iterable[TrendFact],
    shortener_domains: Iterable[str],
) -> DayAggregation:
    """Aggregate one UTC day deterministically.

    Every validated fact contributes exactly once to the category counts.
    Domain counts include only Suspicious/Dangerous facts with a non-empty
    domain that is not an explicitly supplied shortener. Domains are used
    only as supplied by the caller; no URL parsing or reconstruction occurs.
    """

    requested_day = _require_date(day, "day")
    excluded = _normalize_shortener_domains(shortener_domains)
    rows = _validated_rows(requested_day, facts)

    category_counter: Counter[str | None] = Counter()
    domain_counter: Counter[str] = Counter()

    for row in rows:
        category_counter[row.category] += 1

        if row.verdict not in _DOMAIN_VERDICTS or row.domain is None:
            continue
        domain = row.domain.strip().lower()
        if not domain or domain in excluded:
            continue
        domain_counter[domain] += 1

    category_counts = tuple(
        CategoryCount(day=requested_day, category=category, count=category_counter[category])
        for category in CATEGORY_ORDER
        if category_counter[category] > 0
    )
    domain_counts = tuple(
        DomainCount(day=requested_day, domain=domain, count=count)
        for domain, count in sorted(domain_counter.items())
        if count > 0
    )

    return DayAggregation(
        day=requested_day,
        source_count=len(rows),
        category_counts=category_counts,
        domain_counts=domain_counts,
    )


__all__ = [
    "CATEGORY_ORDER",
    "CategoryCount",
    "DayAggregation",
    "DomainCount",
    "TrendAggregationError",
    "TrendFact",
    "aggregate_day",
]
