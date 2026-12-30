"""Reusable backfill command logic for DE-T-070/DE-T-100.

The business logic is the existing ``trends.run.run_trend_rebuild``; this
module only parses explicit dates, loads the explicitly supplied shortener
file/version, runs the same functions as any orchestrator, and returns
content-free evidence. There are no hidden defaults for dates, retries,
schedule, watermark, or connection strings.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from trends.repository import TrendRepository
from trends.run import TrendRunError, run_trend_rebuild
from trends.shorteners import ShortenerRegistryError, load_shorteners

from .runlog import build_evidence


class BackfillInputError(ValueError):
    """A backfill argument is missing or invalid."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


def parse_iso_date(value: str, label: str) -> date:
    if not isinstance(value, str) or len(value) != 10 or value[4] != "-" or value[7] != "-":
        raise BackfillInputError(f"INVALID_{label.upper()}_DATE")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise BackfillInputError(f"INVALID_{label.upper()}_DATE") from None


def run_backfill(
    repository: TrendRepository,
    from_day: date,
    to_day: date,
    shorteners_path: str | Path,
    shortener_version: str,
) -> dict[str, Any]:
    """Run an explicit inclusive UTC backfill and return safe evidence."""

    if from_day > to_day:
        raise BackfillInputError("DATE_RANGE_INVALID")
    try:
        registry = load_shorteners(shorteners_path, shortener_version)
    except ShortenerRegistryError as exc:
        raise BackfillInputError(f"SHORTENERS_INVALID:{type(exc).__name__}") from None
    try:
        result = run_trend_rebuild(repository, from_day, to_day, registry)
    except TrendRunError:
        raise BackfillInputError("BACKFILL_FAILED") from None

    return build_evidence(
        "backfill",
        "ok",
        fromDay=result.from_day.isoformat(),
        toDay=result.to_day.isoformat(),
        shortenerVersion=result.shortener_version,
        completedDayCount=len(result.completed_days),
        totalSourceCount=result.total_source_count,
        totalCategoryRowCount=result.total_category_row_count,
        totalDomainRowCount=result.total_domain_row_count,
    )
