"""DE-T-070: reusable backfill logic tests with an in-memory repository."""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipelines.backfill import (  # noqa: E402
    BackfillInputError,
    parse_iso_date,
    run_backfill,
)
from trends.aggregate import TrendFact  # noqa: E402


class MemoryRepository:
    def __init__(self, facts=None):
        self._facts = facts or {}

    def fetch_facts(self, day):
        return tuple(self._facts.get(day, ()))

    def count_facts(self, day):
        return len(self.fetch_facts(day))

    def replace_day(self, day, category_counts, domain_counts):
        return None


class BackfillLogicTests(unittest.TestCase):
    def _write_shorteners(self, version="shorteners.v1"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "shorteners.txt"
        path.write_text("bit.ly\ntinyurl.com\n", encoding="utf-8")
        return path, version

    def test_successful_backfill_returns_safe_evidence(self):
        facts = {
            date(2026, 1, 1): (
                TrendFact(
                    day=date(2026, 1, 1),
                    category="Scam",
                    verdict="Suspicious",
                    domain="example.org",
                ),
            )
        }
        path, version = self._write_shorteners()
        evidence = run_backfill(
            MemoryRepository(facts),
            date(2026, 1, 1),
            date(2026, 1, 1),
            path,
            version,
        )
        self.assertEqual(evidence["action"], "backfill")
        self.assertEqual(evidence["status"], "ok")
        self.assertEqual(evidence["fromDay"], "2026-01-01")
        self.assertEqual(evidence["toDay"], "2026-01-01")
        self.assertEqual(evidence["completedDayCount"], 1)
        self.assertEqual(evidence["totalSourceCount"], 1)

    def test_invalid_date_range_rejected(self):
        path, version = self._write_shorteners()
        with self.assertRaises(BackfillInputError) as caught:
            run_backfill(
                MemoryRepository(),
                date(2026, 1, 2),
                date(2026, 1, 1),
                path,
                version,
            )
        self.assertEqual(caught.exception.reason, "DATE_RANGE_INVALID")

    def test_shortener_errors_are_safe_codes(self):
        path, version = self._write_shorteners()
        with self.assertRaises(BackfillInputError) as caught:
            run_backfill(
                MemoryRepository(),
                date(2026, 1, 1),
                date(2026, 1, 1),
                path,
                "bad-version",
            )
        self.assertTrue(caught.exception.reason.startswith("SHORTENERS_INVALID"))
        self.assertNotIn("bit.ly", caught.exception.reason)

    def test_parse_iso_date_strict(self):
        self.assertEqual(parse_iso_date("2026-12-31", "from"), date(2026, 12, 31))
        for value in ("2026-2-1", "2026-13-01", "bad", ""):
            with self.subTest(value=value):
                with self.assertRaises(BackfillInputError):
                    parse_iso_date(value, "from")


if __name__ == "__main__":
    unittest.main()
