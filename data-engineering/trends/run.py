"""Version-aware run evidence for DE-T-100 trend rebuilds.

This module records only dates, the shortener registry version supplied for
the run, and aggregate counts. It does not persist a previous shortener
version, define a full-window backfill boundary, or claim that detecting a
version change by itself triggers a complete backfill.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .rebuild import rebuild_range
from .repository import TrendRepository
from .shorteners import ShortenerRegistry


class TrendRunError(RuntimeError):
    """A trend rebuild failed before successful run evidence could be produced."""


@dataclass(frozen=True)
class TrendRunDaySummary:
    """Count-only evidence for one completed UTC day."""

    day: date
    source_count: int
    category_row_count: int
    domain_row_count: int


@dataclass(frozen=True)
class TrendRunResult:
    """Immutable successful-run evidence without domains or fact content."""

    shortener_version: str
    from_day: date
    to_day: date
    completed_days: tuple[date, ...]
    day_summaries: tuple[TrendRunDaySummary, ...]
    total_source_count: int
    total_category_row_count: int
    total_domain_row_count: int


def _version_text(version: str | ShortenerRegistry) -> str:
    if isinstance(version, ShortenerRegistry):
        return version.version
    return version


def shortener_version_changed(
    current_version: str | ShortenerRegistry,
    previous_version: str | ShortenerRegistry,
) -> bool:
    """Return whether two explicitly supplied shortener versions differ.

    This is only a comparison helper. It does not define where a previous
    version is stored, define a full-window backfill boundary, or trigger a
    backfill.
    """

    return _version_text(current_version) != _version_text(previous_version)


def run_trend_rebuild(
    repository: TrendRepository,
    from_day: date,
    to_day: date,
    shortener_registry: ShortenerRegistry,
) -> TrendRunResult:
    """Run an inclusive rebuild and return count-only successful evidence.

    Any failed daily rebuild stops the run and raises ``TrendRunError``; no
    successful partial ``TrendRunResult`` is returned.
    """

    if not isinstance(shortener_registry, ShortenerRegistry):
        raise TrendRunError("shortener_registry must be a ShortenerRegistry")

    try:
        aggregations = rebuild_range(
            repository,
            from_day,
            to_day,
            shortener_registry.domains,
        )
    except Exception as exc:
        raise TrendRunError(
            "trend rebuild failed; no successful run evidence was produced"
        ) from exc

    day_summaries = tuple(
        TrendRunDaySummary(
            day=aggregation.day,
            source_count=aggregation.source_count,
            category_row_count=len(aggregation.category_counts),
            domain_row_count=len(aggregation.domain_counts),
        )
        for aggregation in aggregations
    )

    return TrendRunResult(
        shortener_version=shortener_registry.version,
        from_day=from_day,
        to_day=to_day,
        completed_days=tuple(summary.day for summary in day_summaries),
        day_summaries=day_summaries,
        total_source_count=sum(summary.source_count for summary in day_summaries),
        total_category_row_count=sum(
            summary.category_row_count for summary in day_summaries
        ),
        total_domain_row_count=sum(
            summary.domain_row_count for summary in day_summaries
        ),
    )


__all__ = [
    "TrendRunDaySummary",
    "TrendRunError",
    "TrendRunResult",
    "run_trend_rebuild",
    "shortener_version_changed",
]
