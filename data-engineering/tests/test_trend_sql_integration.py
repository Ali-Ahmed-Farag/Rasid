"""Real SQL Server integration tests for the DE-T-100 Python SQL adapter.

These tests run only when disposable SQL Server connection strings are
supplied through the environment by the local/CI setup. Connection strings
are read from the environment and are never printed or stored in this file.
The setup must create the database with the real Backend migration and the
real ``backend/db/init`` scripts; these tests then seed facts as admin and
exercise the adapter as ``rasid_pipelines``.
"""

from __future__ import annotations

import os
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from trends.aggregate import CategoryCount, DomainCount, TrendFact  # noqa: E402
from trends.rebuild import rebuild_day, rebuild_range  # noqa: E402
from trends.sql_repository import (  # noqa: E402
    SqlTrendRepository,
    SqlTrendRepositoryError,
)

ADMIN_CONNECTION_ENV = "RASID_TREND_SQL_TEST_ADMIN_CONNECTION"
PIPELINES_CONNECTION_ENV = "RASID_TREND_SQL_TEST_PIPELINES_CONNECTION"
REQUIRED_ENV = "RASID_TREND_SQL_INTEGRATION_REQUIRED"

DAY1 = date(2099, 1, 1)
DAY2 = DAY1 + timedelta(days=1)
DAY3 = DAY1 + timedelta(days=2)
TEST_DAYS = (DAY1, DAY2, DAY3)


def _import_pyodbc():
    try:
        import pyodbc
    except ImportError as exc:  # pragma: no cover - exercised only without driver
        raise RuntimeError("pyodbc is required for SQL integration tests") from exc
    return pyodbc


def _is_required() -> bool:
    return os.environ.get(REQUIRED_ENV) == "1"


class TrendSqlIntegrationTests(unittest.TestCase):
    admin_connection_string: str
    pipelines_connection_string: str
    pyodbc: object

    @classmethod
    def setUpClass(cls) -> None:
        admin = os.environ.get(ADMIN_CONNECTION_ENV)
        pipelines = os.environ.get(PIPELINES_CONNECTION_ENV)
        if not admin or not pipelines:
            if _is_required():
                raise RuntimeError("SQL integration connections are required but missing")
            raise unittest.SkipTest("SQL integration connections are not configured")
        cls.admin_connection_string = admin
        cls.pipelines_connection_string = pipelines
        try:
            cls.pyodbc = _import_pyodbc()
        except RuntimeError:
            if _is_required():
                raise
            raise unittest.SkipTest("pyodbc is not installed") from None

    def setUp(self) -> None:
        self._clean_test_days()

    def tearDown(self) -> None:
        self._clean_test_days()

    def _connect_admin(self):
        return self.pyodbc.connect(self.admin_connection_string, autocommit=True)  # type: ignore[attr-defined]

    def _connect_pipelines(self):
        return self.pyodbc.connect(self.pipelines_connection_string, autocommit=False)  # type: ignore[attr-defined]

    def _adapter(self) -> SqlTrendRepository:
        return SqlTrendRepository.from_connection_string(self.pipelines_connection_string)

    def _clean_test_days(self) -> None:
        connection = self._connect_admin()
        try:
            cursor = connection.cursor()
            try:
                for day in TEST_DAYS:
                    cursor.execute(
                        "DELETE FROM dbo.TrendDailyCategoryCounts WHERE [Day] = ?",
                        (day,),
                    )
                    cursor.execute(
                        "DELETE FROM dbo.TrendDailyDomainCounts WHERE [Day] = ?",
                        (day,),
                    )
                    cursor.execute(
                        "DELETE FROM dbo.ScanTrendFacts WHERE [Day] = ?",
                        (day,),
                    )
            finally:
                cursor.close()
        finally:
            connection.close()

    def _seed_fact(self, row: TrendFact) -> None:
        connection = self._connect_admin()
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "INSERT INTO dbo.ScanTrendFacts ([Day], [Category], [Verdict], [Domain]) "
                    "VALUES (?, ?, ?, ?)",
                    (row.day, row.category, row.verdict, row.domain),
                )
            finally:
                cursor.close()
        finally:
            connection.close()

    def _seed_aggregates(self, day, categories, domains) -> None:
        connection = self._connect_admin()
        try:
            cursor = connection.cursor()
            try:
                cursor.executemany(
                    "INSERT INTO dbo.TrendDailyCategoryCounts ([Day], [Category], [Count]) "
                    "VALUES (?, ?, ?)",
                    [(item.day, item.category, item.count) for item in categories],
                )
                cursor.executemany(
                    "INSERT INTO dbo.TrendDailyDomainCounts ([Day], [Domain], [Count]) "
                    "VALUES (?, ?, ?)",
                    [(item.day, item.domain, item.count) for item in domains],
                )
            finally:
                cursor.close()
        finally:
            connection.close()

    def _read_aggregates(self, day):
        connection = self._connect_pipelines()
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "SELECT [Day], [Category], [Count] FROM dbo.TrendDailyCategoryCounts "
                    "WHERE [Day] = ? ORDER BY [Category]",
                    (day,),
                )
                categories = tuple(tuple(row) for row in cursor.fetchall())
                cursor.execute(
                    "SELECT [Day], [Domain], [Count] FROM dbo.TrendDailyDomainCounts "
                    "WHERE [Day] = ? ORDER BY [Domain]",
                    (day,),
                )
                domains = tuple(tuple(row) for row in cursor.fetchall())
            finally:
                cursor.close()
        finally:
            connection.close()
        return categories, domains

    def test_adapter_rebuilds_day_and_replay_has_no_duplicates(self) -> None:
        self._seed_fact(TrendFact(DAY1, "Scam", "Suspicious", "example.com"))
        self._seed_fact(TrendFact(DAY1, "Normal", "Safe", "ignored.example"))
        self._seed_fact(TrendFact(DAY1, "Misinformation", "Dangerous", "short.example"))
        self._seed_fact(TrendFact(DAY1, "Scam", "Dangerous", "example.com"))
        adapter = self._adapter()

        result = rebuild_day(adapter, DAY1, {"short.example"})
        categories, domains = self._read_aggregates(DAY1)

        self.assertEqual(result.source_count, 4)
        self.assertEqual(
            categories,
            (
                (DAY1, "Misinformation", 1),
                (DAY1, "Normal", 1),
                (DAY1, "Scam", 2),
            ),
        )
        self.assertEqual(domains, ((DAY1, "example.com", 2),))

        replay = rebuild_day(adapter, DAY1, {"short.example"})
        replay_categories, replay_domains = self._read_aggregates(DAY1)
        self.assertEqual(replay, result)
        self.assertEqual(replay_categories, categories)
        self.assertEqual(replay_domains, domains)

    def test_range_rebuild_clears_empty_day(self) -> None:
        self._seed_fact(TrendFact(DAY1, "Scam", "Suspicious", "a.example"))
        self._seed_fact(TrendFact(DAY2, "Normal", "Safe", None))
        self._seed_aggregates(
            DAY3,
            [CategoryCount(DAY3, "Normal", 7)],
            [DomainCount(DAY3, "old.example", 3)],
        )
        adapter = self._adapter()

        results = rebuild_range(adapter, DAY1, DAY3, frozenset())

        self.assertEqual([item.day for item in results], [DAY1, DAY2, DAY3])
        self.assertEqual(results[2].source_count, 0)
        self.assertEqual(self._read_aggregates(DAY3), ((), ()))
        self.assertEqual(
            self._read_aggregates(DAY1),
            (((DAY1, "Scam", 1),), ((DAY1, "a.example", 1),)),
        )

    def test_domain_constraint_failure_rolls_back_both_tables(self) -> None:
        old_categories = [CategoryCount(DAY1, "Normal", 7)]
        old_domains = [DomainCount(DAY1, "old.example", 3)]
        self._seed_aggregates(DAY1, old_categories, old_domains)
        adapter = self._adapter()

        with self.assertRaises(SqlTrendRepositoryError):
            adapter.replace_day(
                DAY1,
                [CategoryCount(DAY1, "Scam", 1)],
                [DomainCount(DAY1, "bad.example", 0)],
            )

        self.assertEqual(
            self._read_aggregates(DAY1),
            (((DAY1, "Normal", 7),), ((DAY1, "old.example", 3),)),
        )

    def test_null_category_fails_closed_without_writes(self) -> None:
        self._seed_aggregates(
            DAY1,
            [CategoryCount(DAY1, "Normal", 7)],
            [DomainCount(DAY1, "old.example", 3)],
        )
        self._seed_fact(TrendFact(DAY1, None, "Unsure", None))
        adapter = self._adapter()

        with self.assertRaises(SqlTrendRepositoryError):
            rebuild_day(adapter, DAY1, frozenset())

        self.assertEqual(
            self._read_aggregates(DAY1),
            (((DAY1, "Normal", 7),), ((DAY1, "old.example", 3),)),
        )

    def test_pipelines_permission_denials_are_count_only_error_229(self) -> None:
        connection = self._connect_pipelines()
        try:
            cursor = connection.cursor()
            try:
                cursor.execute("SELECT COUNT(*) FROM dbo.ScanTrendFacts")
                self.assertEqual(cursor.fetchone()[0], 0)
            finally:
                cursor.close()
        finally:
            connection.close()

        for table in ("Reports", "Users", "Scans", "ScanJobs", "TrendIngestionLedger"):
            with self.subTest(table=table):
                connection = self._connect_pipelines()
                try:
                    cursor = connection.cursor()
                    try:
                        with self.assertRaises(Exception) as caught:
                            cursor.execute(f"SELECT COUNT(*) FROM dbo.{table}")
                    finally:
                        cursor.close()
                finally:
                    connection.close()
                self.assertIn("229", str(caught.exception))

    def test_pipelines_cannot_insert_scan_trend_facts(self) -> None:
        """rasid_pipelines must not INSERT into dbo.ScanTrendFacts.

        The INSERT is syntactically valid but must be rejected with SQL
        Server permission error 229 because the restricted login has no
        write permission on facts.
        """
        self._seed_aggregates(
            DAY1,
            [CategoryCount(DAY1, "Normal", 7)],
            [DomainCount(DAY1, "old.example", 3)],
        )
        connection = self._connect_pipelines()
        try:
            cursor = connection.cursor()
            try:
                with self.assertRaises(Exception) as caught:
                    cursor.execute(
                        "INSERT INTO dbo.ScanTrendFacts "
                        "([Day], [Category], [Verdict], [Domain]) "
                        "VALUES (?, ?, ?, ?)",
                        (DAY1, "Scam", "Suspicious", "denial-test.example"),
                    )
            finally:
                cursor.close()
        finally:
            connection.close()

        self.assertIn("229", str(caught.exception))

        # Verify no fact was inserted using an allowed SELECT.
        connection = self._connect_pipelines()
        try:
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "SELECT COUNT(*) FROM dbo.ScanTrendFacts WHERE [Day] = ?",
                    (DAY1,),
                )
                count = cursor.fetchone()[0]
            finally:
                cursor.close()
        finally:
            connection.close()

        self.assertEqual(count, 0)


class _FakeRow(tuple):
    """Tuple subclass mimicking the distinct pyodbc.Row type."""


class _FakeCursor:
    def __init__(self, results):
        self._results = iter(results)
        self._current = []
        self.closed = False

    def execute(self, sql, params=()):
        self._current = next(self._results)

    def fetchall(self):
        return list(self._current)

    def close(self):
        self.closed = True


class _FakeConnection:
    def __init__(self, results):
        self._cursor = _FakeCursor(results)
        self.closed = False

    def cursor(self):
        return self._cursor

    def close(self):
        self.closed = True


class ReadAggregatesTupleTests(unittest.TestCase):
    def test_read_aggregates_returns_plain_tuples_not_row_objects(self) -> None:
        category_rows = [_FakeRow((DAY1, "Scam", 2))]
        domain_rows = [_FakeRow((DAY1, "example.com", 2))]
        connection = _FakeConnection([category_rows, domain_rows])
        case = TrendSqlIntegrationTests.__new__(TrendSqlIntegrationTests)
        case._connect_pipelines = lambda: connection  # type: ignore[method-assign]

        categories, domains = case._read_aggregates(DAY1)

        self.assertEqual(categories, ((DAY1, "Scam", 2),))
        self.assertEqual(domains, ((DAY1, "example.com", 2),))
        self.assertIs(type(categories[0]), tuple)
        self.assertIs(type(domains[0]), tuple)
        self.assertTrue(connection.closed)
        self.assertTrue(connection._cursor.closed)


if __name__ == "__main__":
    unittest.main()
