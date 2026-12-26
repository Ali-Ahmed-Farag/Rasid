"""SQL Server repository adapter for DE-T-100 trend rebuilds.

Driver choice: pyodbc (DB-API 2.0) with the Microsoft ODBC Driver 18 for
SQL Server. It is available for macOS development and Linux x86-64 CI,
supports parameterized SQL and explicit commit/rollback, and is imported
lazily so the pure/unit tests remain standard-library only. The Python
package is pinned in ``data-engineering/requirements.txt``; the ODBC
runtime itself is installed by the development/CI environment.

Consistency rule: for a given day, facts are selected once and cached by
this adapter instance until ``replace_day`` for that day has been attempted.
``count_facts`` therefore derives its result from that same fetched row set;
it never issues a separate SQL ``COUNT`` query that could observe a
different RCSI snapshot.

H-07 gate: the pure aggregation contract can represent a null category,
but this SQL adapter refuses to write a null-category aggregate row until
the H-07 contract is approved. It fails closed before opening a write
transaction in that case.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import date, datetime
from typing import Any

from .aggregate import CategoryCount, DomainCount, TrendFact

SELECT_FACTS_SQL = (
    "SELECT [Day], [Category], [Verdict], [Domain] "
    "FROM dbo.ScanTrendFacts WHERE [Day] = ? "
    "ORDER BY [Category], [Verdict], [Domain]"
)
DELETE_CATEGORY_COUNTS_SQL = (
    "DELETE FROM dbo.TrendDailyCategoryCounts WHERE [Day] = ?"
)
DELETE_DOMAIN_COUNTS_SQL = "DELETE FROM dbo.TrendDailyDomainCounts WHERE [Day] = ?"
INSERT_CATEGORY_COUNT_SQL = (
    "INSERT INTO dbo.TrendDailyCategoryCounts ([Day], [Category], [Count]) "
    "VALUES (?, ?, ?)"
)
INSERT_DOMAIN_COUNT_SQL = (
    "INSERT INTO dbo.TrendDailyDomainCounts ([Day], [Domain], [Count]) "
    "VALUES (?, ?, ?)"
)


class SqlTrendRepositoryError(RuntimeError):
    """SQL adapter failure; messages deliberately contain no row content."""


def _require_date(value: object, label: str = "day") -> date:
    if type(value) is not date:
        raise SqlTrendRepositoryError(f"{label} must be a datetime.date")
    return value


def _coerce_db_date(value: object) -> date:
    if type(value) is date:
        return value
    if isinstance(value, datetime):
        return value.date()
    raise SqlTrendRepositoryError("database Day value must be a date")


def _close_quietly(resource: Any) -> None:
    if resource is None:
        return
    try:
        resource.close()
    except Exception:
        pass


def _rollback_quietly(connection: Any) -> None:
    if connection is None:
        return
    try:
        connection.rollback()
    except Exception:
        pass


class SqlTrendRepository:
    """DB-API repository for the DE-T-100 aggregate tables.

    The connection factory must return a new DB-API connection with
    ``autocommit=False`` semantics (pyodbc enforces this in
    :meth:`from_connection_string`). ``replace_day`` uses exactly one such
    connection/transaction for both aggregate tables.
    """

    def __init__(self, connection_factory: Callable[[], Any]) -> None:
        if not callable(connection_factory):
            raise SqlTrendRepositoryError("connection_factory must be callable")
        self._connection_factory = connection_factory
        self._facts_by_day: dict[date, tuple[TrendFact, ...]] = {}

    @classmethod
    def from_connection_string(cls, connection_string: str) -> SqlTrendRepository:
        """Create an adapter using pyodbc and the supplied connection string."""

        if not isinstance(connection_string, str) or not connection_string:
            raise SqlTrendRepositoryError("connection_string must be a non-empty string")

        def factory() -> Any:
            try:
                import pyodbc
            except ImportError:
                raise SqlTrendRepositoryError("pyodbc driver is not installed") from None
            return pyodbc.connect(connection_string, autocommit=False)

        return cls(factory)

    def fetch_facts(self, day: date) -> tuple[TrendFact, ...]:
        """Return facts for one day, fetching from SQL Server only once."""

        return self._fetch_rows(day)

    def count_facts(self, day: date) -> int:
        """Return the count derived from the same fetched rows, with no COUNT SQL."""

        return len(self._fetch_rows(day))

    def _fetch_rows(self, day: date) -> tuple[TrendFact, ...]:
        requested_day = _require_date(day)
        cached = self._facts_by_day.get(requested_day)
        if cached is not None:
            return cached

        connection = None
        cursor = None
        try:
            connection = self._connection_factory()
            cursor = connection.cursor()
            cursor.execute(SELECT_FACTS_SQL, (requested_day,))
            raw_rows = cursor.fetchall()
            rows = tuple(
                TrendFact(
                    day=_coerce_db_date(row[0]),
                    category=row[1],
                    verdict=row[2],
                    domain=row[3],
                )
                for row in raw_rows
            )
        except SqlTrendRepositoryError:
            raise
        except Exception as exc:
            raise SqlTrendRepositoryError("failed to fetch trend facts") from exc
        finally:
            _close_quietly(cursor)
            _close_quietly(connection)

        self._facts_by_day[requested_day] = rows
        return rows

    def replace_day(
        self,
        day: date,
        category_counts: Iterable[CategoryCount],
        domain_counts: Iterable[DomainCount],
    ) -> None:
        """Atomically replace both aggregate tables for one day.

        One connection/transaction deletes both tables' rows for the day,
        inserts rebuilt category rows, inserts rebuilt domain rows, and only
        then commits. Any failure rolls back both tables.
        """

        requested_day = _require_date(day)
        try:
            try:
                categories = tuple(category_counts)
                domains = tuple(domain_counts)
            except TypeError:
                raise SqlTrendRepositoryError("aggregate counts must be iterable") from None

            if any(item.category is None for item in categories):
                raise SqlTrendRepositoryError(
                    "null category aggregation requires H-07 approval"
                )
            if any(item.day != requested_day for item in categories) or any(
                item.day != requested_day for item in domains
            ):
                raise SqlTrendRepositoryError(
                    "aggregate count day does not match requested day"
                )
        except Exception:
            self._facts_by_day.pop(requested_day, None)
            raise

        connection = None
        cursor = None
        try:
            connection = self._connection_factory()
            cursor = connection.cursor()
            cursor.execute(DELETE_CATEGORY_COUNTS_SQL, (requested_day,))
            cursor.execute(DELETE_DOMAIN_COUNTS_SQL, (requested_day,))
            if categories:
                cursor.executemany(
                    INSERT_CATEGORY_COUNT_SQL,
                    [(item.day, item.category, item.count) for item in categories],
                )
            if domains:
                cursor.executemany(
                    INSERT_DOMAIN_COUNT_SQL,
                    [(item.day, item.domain, item.count) for item in domains],
                )
            connection.commit()
        except SqlTrendRepositoryError:
            _rollback_quietly(connection)
            raise
        except Exception as exc:
            _rollback_quietly(connection)
            raise SqlTrendRepositoryError(
                "failed to atomically replace daily trend aggregates"
            ) from exc
        finally:
            self._facts_by_day.pop(requested_day, None)
            _close_quietly(cursor)
            _close_quietly(connection)


__all__ = [
    "DELETE_CATEGORY_COUNTS_SQL",
    "DELETE_DOMAIN_COUNTS_SQL",
    "INSERT_CATEGORY_COUNT_SQL",
    "INSERT_DOMAIN_COUNT_SQL",
    "SELECT_FACTS_SQL",
    "SqlTrendRepository",
    "SqlTrendRepositoryError",
]
