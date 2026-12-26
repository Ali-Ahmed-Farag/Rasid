"""Pure DE-T-100 daily trend aggregation."""

from .aggregate import (
    DayAggregation,
    CategoryCount,
    DomainCount,
    TrendAggregationError,
    TrendFact,
    aggregate_day,
)

__all__ = [
    "CategoryCount",
    "DayAggregation",
    "DomainCount",
    "TrendAggregationError",
    "TrendFact",
    "aggregate_day",
]
