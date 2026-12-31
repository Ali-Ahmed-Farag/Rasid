"""Area 17: ReDoS / adversarial long-input behaviour.

Two complementary checks:
- a static guard: no shipped pattern may quantify a group with an unbounded
  `*` or `+` (the classic catastrophic-backtracking primitive); bounded
  group quantifiers such as `{6,14}` remain allowed and are exercised below.
- dynamic runs: adversarial inputs are scrubbed inside a generous time bound
  and must stay deterministic.

No external packages are used; timing bounds are deliberately loose so the
tests stay stable on slow machines.
"""

from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pii.engine import scrub  # noqa: E402
from pii.loader import load_patterns  # noqa: E402

PATTERNS_PATH = Path(__file__).resolve().parents[1] / "contracts" / "pii" / "patterns.json"

# Generous upper bound per case: measured worst case on the development
# machine is < 0.3 s for these inputs (see HANDOFF.md test results).
TIME_BOUND_SECONDS = 5.0


class StaticReDoSGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pattern_set = load_patterns(PATTERNS_PATH)

    def test_no_unbounded_quantified_group(self) -> None:
        # `(a+)+`, `(a*)*` and friends are the catastrophic shape.
        offenders = [
            p.id
            for p in self.pattern_set.patterns
            if ")*" in p.regex or ")+" in p.regex
        ]
        self.assertEqual(offenders, [])

    def test_bounded_group_quantifiers_are_present_and_allowed(self) -> None:
        # The contract phone patterns rely on `{m,n}` group quantifiers.
        joined = " ".join(p.regex for p in self.pattern_set.patterns)
        self.assertIn("){", joined)

    def test_no_lookaround_or_backreference_anywhere(self) -> None:
        for p in self.pattern_set.patterns:
            with self.subTest(pattern=p.id):
                self.assertNotIn("(?", p.regex.replace("(?:", "").replace("(?i)", ""))
                self.assertNotIn("\\1", p.regex)


class AdversarialInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pattern_set = load_patterns(PATTERNS_PATH)

    def _timed_scrub(self, text: str) -> tuple[str, float]:
        started = time.perf_counter()
        out = scrub(text, self.pattern_set)
        return out, time.perf_counter() - started

    def _assert_fast_and_deterministic(self, text: str) -> str:
        first, elapsed = self._timed_scrub(text)
        self.assertLess(elapsed, TIME_BOUND_SECONDS, f"took {elapsed:.2f}s")
        second, elapsed2 = self._timed_scrub(text)
        self.assertEqual(first, second)
        self.assertLess(elapsed2, TIME_BOUND_SECONDS)
        return first

    def test_long_text_without_pii(self) -> None:
        text = "a" * 10000
        out = self._assert_fast_and_deterministic(text)
        self.assertEqual(out, text)

    def test_long_text_ending_in_a_non_matching_char(self) -> None:
        # forces the email pattern's greedy class to give back character by
        # character; must stay polynomial, not explode.
        text = "a" * 10000 + "!"
        out = self._assert_fast_and_deterministic(text)
        self.assertEqual(out, text)

    def test_repeated_at_signs(self) -> None:
        text = "a@" * 2000
        out = self._assert_fast_and_deterministic(text)
        self.assertEqual(out, text)

    def test_separator_flood_after_a_label(self) -> None:
        text = "address" + " " * 10000
        out = self._assert_fast_and_deterministic(text)
        self.assertIn("[ADDRESS]", out)

    def test_token_label_followed_by_separator_flood(self) -> None:
        # the value needs at least 8 non-space characters, so the flood is
        # followed by a long enough value; the run must stay fast
        text = "token" + " " * 10000 + "x" * 20
        out = self._assert_fast_and_deterministic(text)
        self.assertIn("[TOKEN]", out)

    def test_digit_flood(self) -> None:
        # DS-15: a 10,000-digit flood is phone fragments, never a complete
        # phone — the guard fails closed fast and deterministically
        # instead of returning partial redactions.
        from pii.engine import ScrubFailedError

        text = "0123456789" * 1000
        messages = []
        for _ in range(2):
            started = time.perf_counter()
            try:
                out = scrub(text, self.pattern_set)
            except ScrubFailedError as exc:
                messages.append(str(exc))
                self.assertLess(
                    time.perf_counter() - started,
                    TIME_BOUND_SECONDS,
                    "fragment failure must stay fast",
                )
            else:
                self.fail(f"digit flood must fail closed, got redaction: {out[:40]!r}")
        self.assertEqual(messages[0], messages[1])
        self.assertEqual(messages[0], "scrub_failed: phone_eg_local")

    def test_arabic_label_flood(self) -> None:
        text = "كلمة" * 3000
        out = self._assert_fast_and_deterministic(text)
        self.assertEqual(out, text)

    def test_repeated_pii_fragments(self) -> None:
        text = "user@x.com 01012345678 token abc1234567 " * 100
        out = self._assert_fast_and_deterministic(text)
        self.assertNotIn("user@x.com", out)
        self.assertNotIn("01012345678", out)
        self.assertEqual(out.count("[EMAIL]"), 100)
        self.assertEqual(out.count("[PHONE]"), 100)

    def test_alternation_flood_against_labeled_patterns(self) -> None:
        # many near-miss labels: the engine must not backtrack catastrophically
        text = "session identifier token password secret address id card " * 200
        out = self._assert_fast_and_deterministic(text)
        self.assertEqual(len(out) > 0, True)

    def test_mixed_script_flood(self) -> None:
        text = ("٠١٢٣٤٥٦٧٨٩" + "abcdef" + "كلمة" + "😀") * 300
        out = self._assert_fast_and_deterministic(text)
        self.assertIsInstance(out, str)


if __name__ == "__main__":
    unittest.main()
