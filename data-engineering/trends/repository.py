"""Repository protocol for DE-T-100 daily trend rebuilds.

This module defines only the persistence boundary used by the rebuild
orchestration. It deliberately does not implement SQL Server access.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from typing import Protocol

from .aggregate import CategoryCount, DomainCount, TrendFact


class TrendRepository(Protocol):
    """Persistence boundary for one daily trend rebuild.

    Implementations must provide facts for exactly the requested day and a
    direct fact count for that same day.

    ``replace_day`` MUST atomically:

    - delete the day's rows from both aggregate tables;
    - insert the category rows;
    - insert the domain rows;
    - commit both replacements together; and
    - roll back both tables on any failure.

    A failed ``replace_day`` must therefore leave both previously stored
    aggregate datasets for the day intact.
    """

    def fetch_facts(self, day: date) -> Iterable[TrendFact]:
        """Return every fact row for exactly ``day``."""
        ...

    def count_facts(self, day: date) -> int:
        """Return the fact count for exactly ``day``.

        Implementations must keep this count consistent with the fact rows
        returned by :meth:`fetch_facts` for the same rebuild. In particular,
        a SQL implementation must not issue a separate ``COUNT`` query that
        can observe a different snapshot from the fetch.
        """
        ...

    def replace_day(
        self,
        day: date,
        category_counts: Iterable[CategoryCount],
        domain_counts: Iterable[DomainCount],
    ) -> None:
        """Atomically replace both aggregate datasets for ``day``."""
        ...


__all__ = ["TrendRepository"]
