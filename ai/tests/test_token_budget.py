"""Test shared scan accounting without real providers or tokenizers."""

import unittest
from concurrent.futures import ThreadPoolExecutor

from rasid_ai.token_budget import (
    ScanTokenBudget,
    TokenAccountingError,
    TokenBudgetExceeded,
)


class TokenBudgetTests(unittest.TestCase):
    def test_reservations_and_usage_are_shared_across_calls(self):
        budget = ScanTokenBudget(100)
        first = budget.reserve(60)
        budget.settle(first, used_tokens=40)
        second = budget.reserve(50)
        budget.settle(second, used_tokens=30)
        self.assertEqual(budget.charged, 70)
        self.assertEqual(budget.remaining, 30)

    def test_exhaustion_prevents_new_reservation(self):
        budget = ScanTokenBudget(100)
        budget.reserve(80)
        with self.assertRaises(TokenBudgetExceeded):
            budget.reserve(21)
        self.assertEqual(budget.charged, 80)

    def test_unknown_usage_keeps_full_reservation_charged(self):
        budget = ScanTokenBudget(100)
        ticket = budget.reserve(60)
        budget.settle(ticket, used_tokens=None)
        self.assertEqual(budget.charged, 60)
        self.assertEqual(budget.remaining, 40)

    def test_invalid_counts_are_rejected(self):
        for value in (True, 0, -1, "100", None):
            with self.subTest(value=value):
                with self.assertRaises(TokenAccountingError):
                    ScanTokenBudget(value)

        budget = ScanTokenBudget(100)
        for value in (True, 0, -1, "10", None):
            with self.subTest(reservation=value):
                with self.assertRaises(TokenAccountingError):
                    budget.reserve(value)

        ticket = budget.reserve(20)
        for value in (True, -1, "10"):
            with self.subTest(usage=value):
                with self.assertRaises(TokenAccountingError):
                    budget.settle(ticket, used_tokens=value)
        self.assertEqual(budget.charged, 20)

    def test_ticket_cannot_be_unknown_or_settled_twice(self):
        budget = ScanTokenBudget(100)
        with self.assertRaises(TokenAccountingError):
            budget.settle(object(), used_tokens=10)
        ticket = budget.reserve(20)
        budget.settle(ticket, used_tokens=10)
        with self.assertRaises(TokenAccountingError):
            budget.settle(ticket, used_tokens=10)
        self.assertEqual(budget.charged, 10)

    def test_overrun_is_recorded_and_blocks_further_spending(self):
        budget = ScanTokenBudget(100)
        ticket = budget.reserve(80)
        with self.assertRaises(TokenAccountingError):
            budget.settle(ticket, used_tokens=110)
        self.assertEqual(budget.charged, 110)
        self.assertEqual(budget.remaining, 0)
        with self.assertRaises(TokenBudgetExceeded):
            budget.reserve(1)

    def test_concurrent_reservations_cannot_overspend(self):
        budget = ScanTokenBudget(100)

        def reserve():
            try:
                budget.reserve(60)
                return True
            except TokenBudgetExceeded:
                return False

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: reserve(), range(4)))

        self.assertEqual(sum(results), 1)
        self.assertEqual(budget.charged, 60)


if __name__ == "__main__":
    unittest.main(verbosity=2)
