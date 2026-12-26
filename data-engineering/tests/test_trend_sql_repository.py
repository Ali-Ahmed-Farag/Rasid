"""DE-T-100 SQL adapter unit tests using a controlled DB-API fake.

These tests assert the adapter's SQL text, parameter order, transaction
calls, and cleanup. They do not connect to SQL Server; real adapter proof
lives in test_trend_sql_integration.py when a disposable SQL Server is
configured.
"""

from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from trends.aggregate import CategoryCount, DomainCount, TrendFact  # noqa: E402
from trends.rebuild import rebuild_day  # noqa: E402
from trends.sql_repository import (  # noqa: E402
    DELETE_CATEGORY_COUNTS_SQL,
    DELETE_DOMAIN_COUNTS_SQL,
    INSERT_CATEGORY_COUNT_SQL,
    INSERT_DOMAIN_COUNT_SQL,
    SELECT_FACTS_SQL,
    SqlTrendRepository,
    SqlTrendRepositoryError,
)

DAY = date(2026, 12, 26)
OTHER_DAY = date(2026, 12, 27)


def fact(
    category: str | None = "Scam",
    verdict: str = "Safe",
    domain: str | None = None,
    day: date = DAY,
) -> TrendFact:
    return TrendFact(day=day, category=category, verdict=verdict, domain=domain)


class FakeDbError(RuntimeError):
    """Simulated DB-API failure."""


class FakeDatabase:
    def __init__(self, facts_by_day=None):
        self.facts = {
            day: tuple((row.day, row.category, row.verdict, row.domain) for row in rows)
            for day, rows in (facts_by_day or {}).items()
        }
        self.categories: dict[date, list[tuple]] = {}
        self.domains: dict[date, list[tuple]] = {}
        self.log: list[tuple] = []
        self.connections: list[FakeConnection] = []
        self.fail_on: str | None = None
        self.fail_on_select = False

    def connect(self):
        connection = FakeConnection(self)
        self.connections.append(connection)
        return connection

    def set_facts(self, day, facts) -> None:
        self.facts[day] = tuple(
            (row.day, row.category, row.verdict, row.domain) for row in facts
        )

    def seed_aggregates(self, day, categories, domains) -> None:
        self.categories[day] = [(item.day, item.category, item.count) for item in categories]
        self.domains[day] = [(item.day, item.domain, item.count) for item in domains]

    def stored_categories(self, day):
        return tuple(self.categories.get(day, ()))

    def stored_domains(self, day):
        return tuple(self.domains.get(day, ()))


class FakeConnection:
    def __init__(self, database: FakeDatabase) -> None:
        self.database = database
        self.cursors: list[FakeCursor] = []
        self.closed = False
        self.committed = False
        self.rolled_back = False
        self._snapshot = None

    def cursor(self):
        cursor = FakeCursor(self)
        self.cursors.append(cursor)
        return cursor

    def _snapshot_if_needed(self) -> None:
        if self._snapshot is None:
            self._snapshot = (
                {day: list(rows) for day, rows in self.database.categories.items()},
                {day: list(rows) for day, rows in self.database.domains.items()},
            )

    def commit(self) -> None:
        self.database.log.append(("commit",))
        self.committed = True
        self._snapshot = None

    def rollback(self) -> None:
        self.database.log.append(("rollback",))
        self.rolled_back = True
        if self._snapshot is not None:
            self.database.categories, self.database.domains = self._snapshot
            self._snapshot = None

    def close(self) -> None:
        self.closed = True
        self.database.log.append(("connection_close",))


class FakeCursor:
    def __init__(self, connection: FakeConnection) -> None:
        self.connection = connection
        self.database = connection.database
        self.closed = False
        self._result: list[tuple] = []

    def execute(self, sql, params=()):
        params = tuple(params)
        self.database.log.append(("execute", sql, params))
        if sql.startswith("SELECT"):
            if self.database.fail_on_select:
                raise FakeDbError("simulated select failure")
            self._result = list(self.database.facts.get(params[0], ()))
            return
        self.connection._snapshot_if_needed()
        if sql == DELETE_CATEGORY_COUNTS_SQL:
            self.database.categories.pop(params[0], None)
        elif sql == DELETE_DOMAIN_COUNTS_SQL:
            self.database.domains.pop(params[0], None)
        else:  # pragma: no cover - protects the fake contract
            raise AssertionError(f"unexpected execute SQL: {sql}")

    def executemany(self, sql, rows):
        rows_tuple = tuple(tuple(row) for row in rows)
        self.database.log.append(("executemany", sql, rows_tuple))
        self.connection._snapshot_if_needed()
        if sql == INSERT_CATEGORY_COUNT_SQL:
            if self.database.fail_on == "category":
                raise FakeDbError("simulated category insert failure")
            for row in rows_tuple:
                self.database.categories.setdefault(row[0], []).append(row)
        elif sql == INSERT_DOMAIN_COUNT_SQL:
            if self.database.fail_on == "domain":
                raise FakeDbError("simulated domain insert failure")
            for row in rows_tuple:
                self.database.domains.setdefault(row[0], []).append(row)
        else:  # pragma: no cover - protects the fake contract
            raise AssertionError(f"unexpected executemany SQL: {sql}")

    def fetchall(self):
        return list(self._result)

    def close(self) -> None:
        self.closed = True
        self.database.log.append(("cursor_close",))


def sql_statements(database: FakeDatabase) -> list[str]:
    return [entry[1] for entry in database.log if entry[0] in {"execute", "executemany"}]


def sample_facts():
    return (
        fact(verdict="Suspicious", domain="example.com"),
        fact(category="Normal", verdict="Safe", domain="ignored.example"),
        fact(category=None, verdict="Unsure"),
        fact(category="Misinformation", verdict="Dangerous", domain="short.example"),
    )


class SqlFetchTests(unittest.TestCase):
    def test_fetch_selects_only_approved_columns_once_and_count_derives_from_rows(self) -> None:
        database = FakeDatabase({DAY: sample_facts()})
        repository = SqlTrendRepository(database.connect)

        rows = repository.fetch_facts(DAY)
        count = repository.count_facts(DAY)

        self.assertEqual(len(rows), 4)
        self.assertEqual(count, 4)
        statements = sql_statements(database)
        self.assertEqual(statements, [SELECT_FACTS_SQL])
        self.assertIn("[Day], [Category], [Verdict], [Domain]", SELECT_FACTS_SQL)
        self.assertIn("FROM dbo.ScanTrendFacts", SELECT_FACTS_SQL)
        self.assertIn("WHERE [Day] = ?", SELECT_FACTS_SQL)
        self.assertEqual(
            [entry[2] for entry in database.log if entry[0] == "execute"],
            [(DAY,)],
        )
        self.assertFalse(any("COUNT(" in sql.upper() for sql in statements))
        for forbidden in ("Reports", "Users", "Scans", "ScanJobs", "TrendIngestionLedger"):
            self.assertFalse(any(forbidden in sql for sql in statements))

    def test_rebuild_day_with_sql_adapter_fetches_once_and_reconciles_from_rows(self) -> None:
        facts = (
            fact(verdict="Suspicious", domain="example.com"),
            fact(category="Normal", verdict="Safe", domain="ignored.example"),
            fact(category="Misinformation", verdict="Dangerous", domain="short.example"),
            fact(verdict="Dangerous", domain="example.com"),
        )
        database = FakeDatabase({DAY: facts})
        repository = SqlTrendRepository(database.connect)

        result = rebuild_day(repository, DAY, {"SHORT.example"})

        self.assertEqual(result.source_count, 4)
        self.assertEqual(
            result.category_counts,
            (
                CategoryCount(DAY, "Scam", 2),
                CategoryCount(DAY, "Misinformation", 1),
                CategoryCount(DAY, "Normal", 1),
            ),
        )
        self.assertEqual(result.domain_counts, (DomainCount(DAY, "example.com", 2),))
        self.assertEqual(sql_statements(database).count(SELECT_FACTS_SQL), 1)

    def test_fetch_failure_closes_cursor_and_connection(self) -> None:
        database = FakeDatabase({DAY: sample_facts()})
        database.fail_on_select = True
        repository = SqlTrendRepository(database.connect)

        with self.assertRaises(SqlTrendRepositoryError):
            repository.fetch_facts(DAY)

        self.assertTrue(database.connections[0].closed)
        self.assertTrue(database.connections[0].cursors[0].closed)


class SqlReplaceTests(unittest.TestCase):
    def test_replace_deletes_both_before_inserts_and_commits_once(self) -> None:
        database = FakeDatabase()
        database.seed_aggregates(
            DAY,
            [CategoryCount(DAY, "Normal", 7)],
            [DomainCount(DAY, "old.example", 3)],
        )
        repository = SqlTrendRepository(database.connect)
        categories = (CategoryCount(DAY, "Scam", 2), CategoryCount(DAY, "Normal", 1))
        domains = (DomainCount(DAY, "example.com", 1), DomainCount(DAY, "tiny.example", 1))

        repository.replace_day(DAY, categories, domains)

        self.assertEqual(
            sql_statements(database),
            [
                DELETE_CATEGORY_COUNTS_SQL,
                DELETE_DOMAIN_COUNTS_SQL,
                INSERT_CATEGORY_COUNT_SQL,
                INSERT_DOMAIN_COUNT_SQL,
            ],
        )
        self.assertEqual(
            [entry[2] for entry in database.log if entry[0] == "execute"],
            [(DAY,), (DAY,)],
        )
        self.assertEqual(
            [entry[2] for entry in database.log if entry[0] == "executemany"],
            [
                ((DAY, "Scam", 2), (DAY, "Normal", 1)),
                ((DAY, "example.com", 1), (DAY, "tiny.example", 1)),
            ],
        )
        self.assertEqual([entry for entry in database.log if entry[0] == "commit"], [("commit",)])
        self.assertEqual([entry for entry in database.log if entry[0] == "rollback"], [])
        self.assertEqual(database.stored_categories(DAY), ((DAY, "Scam", 2), (DAY, "Normal", 1)))
        self.assertEqual(
            database.stored_domains(DAY),
            ((DAY, "example.com", 1), (DAY, "tiny.example", 1)),
        )
        self.assertTrue(database.connections[0].closed)
        self.assertTrue(database.connections[0].cursors[0].closed)

    def test_category_insert_failure_rolls_back_both_tables(self) -> None:
        database = FakeDatabase()
        database.fail_on = "category"
        old_categories = [CategoryCount(DAY, "Normal", 7)]
        old_domains = [DomainCount(DAY, "old.example", 3)]
        database.seed_aggregates(DAY, old_categories, old_domains)
        repository = SqlTrendRepository(database.connect)

        with self.assertRaises(SqlTrendRepositoryError):
            repository.replace_day(
                DAY,
                (CategoryCount(DAY, "Scam", 1),),
                (DomainCount(DAY, "example.com", 1),),
            )

        self.assertEqual(database.stored_categories(DAY), ((DAY, "Normal", 7),))
        self.assertEqual(database.stored_domains(DAY), ((DAY, "old.example", 3),))
        self.assertEqual(len([entry for entry in database.log if entry[0] == "rollback"]), 1)
        self.assertEqual([entry for entry in database.log if entry[0] == "commit"], [])
        self.assertTrue(database.connections[0].closed)
        self.assertTrue(database.connections[0].cursors[0].closed)

    def test_domain_insert_failure_rolls_back_both_tables(self) -> None:
        database = FakeDatabase()
        database.fail_on = "domain"
        database.seed_aggregates(
            DAY,
            [CategoryCount(DAY, "Normal", 7)],
            [DomainCount(DAY, "old.example", 3)],
        )
        repository = SqlTrendRepository(database.connect)

        with self.assertRaises(SqlTrendRepositoryError):
            repository.replace_day(
                DAY,
                (CategoryCount(DAY, "Scam", 1),),
                (DomainCount(DAY, "example.com", 1),),
            )

        self.assertEqual(database.stored_categories(DAY), ((DAY, "Normal", 7),))
        self.assertEqual(database.stored_domains(DAY), ((DAY, "old.example", 3),))
        self.assertEqual(len([entry for entry in database.log if entry[0] == "rollback"]), 1)

    def test_empty_day_replace_deletes_and_commits_without_inserts(self) -> None:
        database = FakeDatabase()
        database.seed_aggregates(
            DAY,
            [CategoryCount(DAY, "Normal", 7)],
            [DomainCount(DAY, "old.example", 3)],
        )
        repository = SqlTrendRepository(database.connect)

        repository.replace_day(DAY, (), ())

        self.assertEqual(
            sql_statements(database),
            [DELETE_CATEGORY_COUNTS_SQL, DELETE_DOMAIN_COUNTS_SQL],
        )
        self.assertEqual(database.stored_categories(DAY), ())
        self.assertEqual(database.stored_domains(DAY), ())

    def test_replay_same_day_does_not_duplicate_rows(self) -> None:
        database = FakeDatabase({DAY: sample_facts()[:2]})
        repository = SqlTrendRepository(database.connect)
        categories = (CategoryCount(DAY, "Scam", 1), CategoryCount(DAY, "Normal", 1))
        domains = (DomainCount(DAY, "example.com", 1),)

        repository.replace_day(DAY, categories, domains)
        repository.replace_day(DAY, categories, domains)

        self.assertEqual(database.stored_categories(DAY), ((DAY, "Scam", 1), (DAY, "Normal", 1)))
        self.assertEqual(database.stored_domains(DAY), ((DAY, "example.com", 1),))

    def test_null_category_is_rejected_before_opening_write_transaction(self) -> None:
        database = FakeDatabase()
        repository = SqlTrendRepository(database.connect)

        with self.assertRaises(SqlTrendRepositoryError):
            repository.replace_day(
                DAY,
                (CategoryCount(DAY, None, 1),),
                (),
            )

        self.assertEqual(database.connections, [])
        self.assertEqual(database.log, [])


class SqlCacheInvalidationTests(unittest.TestCase):
    def _select_params(self, database: FakeDatabase, day: date):
        return [
            entry[2]
            for entry in database.log
            if entry[0] == "execute" and entry[1] == SELECT_FACTS_SQL and entry[2] == (day,)
        ]

    def test_null_category_failure_invalidates_cache_and_refetches(self) -> None:
        original = (fact(domain="old.example"),)
        replacement = (fact(category="Normal", domain="other.example"),)
        database = FakeDatabase({DAY: original})
        repository = SqlTrendRepository(database.connect)
        self.assertEqual(repository.fetch_facts(DAY), original)

        with self.assertRaises(SqlTrendRepositoryError):
            repository.replace_day(DAY, (CategoryCount(DAY, None, 1),), ())

        database.set_facts(DAY, replacement)
        self.assertEqual(repository.fetch_facts(DAY), replacement)
        self.assertEqual(len(self._select_params(database, DAY)), 2)

    def test_day_mismatch_failure_invalidates_cache_and_refetches(self) -> None:
        original = (fact(domain="old.example"),)
        replacement = (fact(category="Normal", domain="other.example"),)
        database = FakeDatabase({DAY: original})
        repository = SqlTrendRepository(database.connect)
        self.assertEqual(repository.fetch_facts(DAY), original)

        with self.assertRaises(SqlTrendRepositoryError):
            repository.replace_day(DAY, (CategoryCount(OTHER_DAY, "Scam", 1),), ())

        database.set_facts(DAY, replacement)
        self.assertEqual(repository.fetch_facts(DAY), replacement)
        self.assertEqual(len(self._select_params(database, DAY)), 2)

    def test_materialization_failure_invalidates_cache_and_refetches(self) -> None:
        original = (fact(domain="old.example"),)
        replacement = (fact(category="Normal", domain="other.example"),)
        database = FakeDatabase({DAY: original})
        repository = SqlTrendRepository(database.connect)
        self.assertEqual(repository.fetch_facts(DAY), original)

        def failing_counts():
            yield CategoryCount(DAY, "Scam", 1)
            raise RuntimeError("simulated iterable failure")

        with self.assertRaises(RuntimeError):
            repository.replace_day(DAY, failing_counts(), ())

        database.set_facts(DAY, replacement)
        self.assertEqual(repository.fetch_facts(DAY), replacement)
        self.assertEqual(len(self._select_params(database, DAY)), 2)

    def test_transactional_failure_still_invalidates_cache(self) -> None:
        original = (fact(domain="old.example"),)
        replacement = (fact(category="Normal", domain="other.example"),)
        database = FakeDatabase({DAY: original})
        database.fail_on = "domain"
        repository = SqlTrendRepository(database.connect)
        self.assertEqual(repository.fetch_facts(DAY), original)

        with self.assertRaises(SqlTrendRepositoryError):
            repository.replace_day(
                DAY,
                (CategoryCount(DAY, "Scam", 1),),
                (DomainCount(DAY, "example.com", 1),),
            )

        database.fail_on = None
        database.set_facts(DAY, replacement)
        self.assertEqual(repository.fetch_facts(DAY), replacement)
        self.assertEqual(len(self._select_params(database, DAY)), 2)

    def test_failed_replacement_does_not_invalidate_other_day_cache(self) -> None:
        day_facts = (fact(domain="day.example"),)
        other_facts = (fact(day=OTHER_DAY, category="Normal", domain="other.example"),)
        database = FakeDatabase({DAY: day_facts, OTHER_DAY: other_facts})
        repository = SqlTrendRepository(database.connect)
        self.assertEqual(repository.fetch_facts(DAY), day_facts)
        self.assertEqual(repository.fetch_facts(OTHER_DAY), other_facts)

        with self.assertRaises(SqlTrendRepositoryError):
            repository.replace_day(DAY, (CategoryCount(DAY, None, 1),), ())

        new_day_facts = (fact(category="Normal", domain="new.example"),)
        new_other_facts = (
            fact(day=OTHER_DAY, category="Scam", domain="new-other.example"),
        )
        database.set_facts(DAY, new_day_facts)
        database.set_facts(OTHER_DAY, new_other_facts)

        self.assertEqual(repository.fetch_facts(OTHER_DAY), other_facts)
        self.assertEqual(repository.fetch_facts(DAY), new_day_facts)
        self.assertEqual(len(self._select_params(database, OTHER_DAY)), 1)
        self.assertEqual(len(self._select_params(database, DAY)), 2)


if __name__ == "__main__":
    unittest.main()
