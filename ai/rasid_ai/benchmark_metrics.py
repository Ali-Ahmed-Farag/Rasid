"""Aggregate content-free benchmark measurements."""

import math
from dataclasses import dataclass
from statistics import mean, median


ROUTES = ("text", "link", "image")
MODES = ("single", "bilingual")

OUTCOMES = (
    "success",
    "failed",
    "timeout",
    "budget_exhausted",
    "privacy_failure",
    "invalid_response",
)


@dataclass(frozen=True)
class ScanMeasurement:
    """Record numeric measurements without retaining scan content."""

    route: str
    mode: str
    latency_seconds: float
    outcome: str
    contract_valid: bool
    input_tokens: int | None
    output_tokens: int | None
    charged_tokens: int
    provider_calls: int

    def __post_init__(self):
        if self.route not in ROUTES:
            raise ValueError("Invalid benchmark route.")

        if self.mode not in MODES:
            raise ValueError("Invalid benchmark mode.")

        if self.outcome not in OUTCOMES:
            raise ValueError("Invalid benchmark outcome.")

        if (
            type(self.latency_seconds) not in (int, float)
            or not math.isfinite(self.latency_seconds)
            or self.latency_seconds < 0
        ):
            raise ValueError("Invalid benchmark latency.")

        if type(self.contract_valid) is not bool:
            raise ValueError("Invalid contract validity.")

        if self.contract_valid != (self.outcome == "success"):
            raise ValueError("Inconsistent benchmark outcome.")

        for value in (
            self.input_tokens,
            self.output_tokens,
        ):
            if value is not None and (
                type(value) is not int or value < 0
            ):
                raise ValueError("Invalid provider token count.")

        for value in (
            self.charged_tokens,
            self.provider_calls,
        ):
            if type(value) is not int or value < 0:
                raise ValueError("Invalid benchmark counter.")

        if (
            self.input_tokens is None
        ) != (
            self.output_tokens is None
        ):
            raise ValueError("Incomplete provider token usage.")

        if self.provider_calls == 0 and (
            self.input_tokens not in (0, None)
            or self.output_tokens not in (0, None)
        ):
            raise ValueError("Unexpected provider token usage.")

    @property
    def total_tokens(self):
        if self.input_tokens is None:
            return None

        return self.input_tokens + self.output_tokens


def nearest_rank(values, percentile):
    """Return the nearest-rank percentile of nonnegative measurements."""

    if (
        type(percentile) not in (int, float)
        or not math.isfinite(percentile)
        or not 0 < percentile <= 100
    ):
        raise ValueError("Invalid percentile.")

    ordered = sorted(values)

    if not ordered:
        return None

    if any(
        type(value) not in (int, float)
        or not math.isfinite(value)
        or value < 0
        for value in ordered
    ):
        raise ValueError("Invalid measurement.")

    rank = math.ceil(len(ordered) * percentile / 100)

    return ordered[rank - 1]


def summarize_numbers(values):
    """Summarize numeric values while preserving missing measurements."""

    known = [value for value in values if value is not None]

    if not known:
        return {
            "known_count": 0,
            "missing_count": len(values),
            "mean": None,
            "p50": None,
            "p95": None,
            "max": None,
        }

    return {
        "known_count": len(known),
        "missing_count": len(values) - len(known),
        "mean": mean(known),
        "p50": median(known),
        "p95": nearest_rank(known, 95),
        "max": max(known),
    }


def summarize_scans(measurements):
    """Aggregate one route and mode without hiding failed scans."""

    rows = list(measurements)

    if not rows:
        raise ValueError("No benchmark measurements.")

    if any(type(row) is not ScanMeasurement for row in rows):
        raise ValueError("Invalid benchmark measurement.")

    route = rows[0].route
    mode = rows[0].mode

    if any(
        row.route != route or row.mode != mode
        for row in rows
    ):
        raise ValueError("Mixed benchmark groups.")

    successful = [
        row for row in rows if row.outcome == "success"
    ]

    return {
        "route": route,
        "mode": mode,
        "scan_count": len(rows),
        "success_count": len(successful),
        "failure_count": len(rows) - len(successful),
        "failure_rate": (
            (len(rows) - len(successful)) / len(rows)
        ),
        "contract_valid_count": sum(
            row.contract_valid for row in rows
        ),
        "outcome_counts": {
            outcome: sum(
                row.outcome == outcome for row in rows
            )
            for outcome in OUTCOMES
        },
        "latency_seconds_all": summarize_numbers([
            row.latency_seconds for row in rows
        ]),
        "latency_seconds_success": summarize_numbers([
            row.latency_seconds for row in successful
        ]),
        "input_tokens": summarize_numbers([
            row.input_tokens for row in rows
        ]),
        "output_tokens": summarize_numbers([
            row.output_tokens for row in rows
        ]),
        "total_tokens": summarize_numbers([
            row.total_tokens for row in rows
        ]),
        "charged_tokens": summarize_numbers([
            row.charged_tokens for row in rows
        ]),
        "provider_calls": summarize_numbers([
            row.provider_calls for row in rows
        ]),
    }
