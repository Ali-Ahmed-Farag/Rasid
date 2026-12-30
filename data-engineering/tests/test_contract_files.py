"""End-to-end validation of the shipped contract artifacts.

These tests pin the on-disk `patterns.json` and `cases.json` to the
authoritative contract (Master Spec v1.2.5 §§12.1, 15.3 / BD-90..95,
plus the BD-96 candidate in HANDOFF §11.2) and run
every case through the DE reference implementation.

The fixtures are synthetic, reserved-safe strings. Passing them is evidence
about this reference implementation only; it is not evidence of .NET parity
and not evidence of Data Science enforcement.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pii.dialect import validate_pattern_regex  # noqa: E402
from pii.engine import ScrubFailedError, scrub  # noqa: E402
from pii.loader import (  # noqa: E402
    ALLOWED_PLACEHOLDERS,
    ContractError,
    load_cases,
    load_patterns,
)
from pii.normalize import NORMALIZATION_ORDER  # noqa: E402

CONTRACT_DIR = Path(__file__).resolve().parents[1] / "contracts" / "pii"
PATTERNS_PATH = CONTRACT_DIR / "patterns.json"
CASES_PATH = CONTRACT_DIR / "cases.json"

PATTERN_FILE_KEYS = {"version", "normalization", "patterns"}
PATTERN_KEYS = {"id", "regex", "replacement"}
CASE_KEYS = {"id", "input", "expected", "patternIds"}
CASE_OPTIONAL_KEYS = CASE_KEYS | {"expectFailure"}


def _load_raw(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


class ShippedPatternsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = _load_raw(PATTERNS_PATH)
        cls.pattern_set = load_patterns(PATTERNS_PATH)

    def test_file_is_a_json_object(self) -> None:
        self.assertIsInstance(self.raw, dict)

    def test_top_level_keys_are_exactly_the_contract(self) -> None:
        self.assertEqual(set(self.raw), PATTERN_FILE_KEYS)
        self.assertNotIn("flags", self.raw)

    def test_version_is_a_non_empty_string(self) -> None:
        version = self.raw["version"]
        self.assertIsInstance(version, str)
        self.assertTrue(version.strip())
        self.assertEqual(version, "1.3.0")
        self.assertEqual(self.pattern_set.version, version)

    def test_normalization_is_the_four_contract_steps_in_order(self) -> None:
        self.assertEqual(
            self.raw["normalization"],
            ["digits_to_ascii", "strip_diacritics", "strip_tatweel", "strip_invisible_marks"],
        )
        self.assertEqual(self.raw["normalization"], list(NORMALIZATION_ORDER))

    def test_patterns_is_a_non_empty_array(self) -> None:
        self.assertIsInstance(self.raw["patterns"], list)
        self.assertGreater(len(self.raw["patterns"]), 0)

    def test_every_pattern_has_exactly_three_fields(self) -> None:
        for item in self.raw["patterns"]:
            with self.subTest(item=item.get("id")):
                self.assertEqual(set(item), PATTERN_KEYS)
                self.assertNotIn("flags", item)

    def test_pattern_ids_are_unique_and_non_empty(self) -> None:
        ids = [p["id"] for p in self.raw["patterns"]]
        self.assertTrue(all(isinstance(i, str) and i.strip() for i in ids))
        self.assertEqual(len(ids), len(set(ids)))

    def test_every_replacement_is_from_the_closed_allow_list(self) -> None:
        for item in self.raw["patterns"]:
            with self.subTest(pattern=item["id"]):
                self.assertIn(item["replacement"], ALLOWED_PLACEHOLDERS)

    def test_replacement_is_a_single_placeholder(self) -> None:
        for item in self.raw["patterns"]:
            with self.subTest(pattern=item["id"]):
                self.assertEqual(item["replacement"].count("["), 1)
                self.assertEqual(item["replacement"].count("]"), 1)

    def test_all_eight_placeholders_are_covered(self) -> None:
        used = {p["replacement"] for p in self.raw["patterns"]}
        self.assertEqual(used, set(ALLOWED_PLACEHOLDERS))

    def test_file_order_is_preserved_by_the_loader(self) -> None:
        self.assertEqual(
            [p.id for p in self.pattern_set.patterns],
            [p["id"] for p in self.raw["patterns"]],
        )

    def test_every_regex_passes_the_shared_dialect(self) -> None:
        for item in self.raw["patterns"]:
            with self.subTest(pattern=item["id"]):
                validate_pattern_regex(item["id"], item["regex"])

    def test_no_regex_matches_the_empty_string(self) -> None:
        # BD-93: `load_patterns` performs the probe; re-assert it explicitly.
        for pattern in self.pattern_set.patterns:
            with self.subTest(pattern=pattern.id):
                self.assertIsNone(pattern.compiled.search(""))

    def test_only_a_leading_bare_i_flag_is_used(self) -> None:
        for item in self.raw["patterns"]:
            with self.subTest(pattern=item["id"]):
                regex = item["regex"]
                expected = 1 if regex.startswith("(?i)") else 0
                self.assertEqual(regex.count("(?i)"), expected)
                for other in ("(?m", "(?s", "(?x", "(?u", "(?a", "(?L"):
                    self.assertNotIn(other, regex)


class ShippedCasesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = _load_raw(CASES_PATH)
        cls.pattern_set = load_patterns(PATTERNS_PATH)
        cls.cases = load_cases(
            CASES_PATH, frozenset(p.id for p in cls.pattern_set.patterns)
        )

    def test_file_is_a_non_empty_array(self) -> None:
        self.assertIsInstance(self.raw, list)
        self.assertGreater(len(self.raw), 0)

    def test_every_case_has_exactly_four_fields(self) -> None:
        for item in self.raw:
            with self.subTest(case=item.get("id")):
                # DS-15/BD-96: expectFailure is the only permitted optional key.
                self.assertIn(set(item), (CASE_KEYS, CASE_OPTIONAL_KEYS))
                if "expectFailure" in item:
                    self.assertIs(item["expectFailure"], True)

    def test_case_ids_are_unique_and_non_empty(self) -> None:
        ids = [c["id"] for c in self.raw]
        self.assertTrue(all(isinstance(i, str) and i.strip() for i in ids))
        self.assertEqual(len(ids), len(set(ids)))

    def test_case_order_is_preserved(self) -> None:
        self.assertEqual(
            [c.id for c in self.cases], [c["id"] for c in self.raw]
        )

    def test_pattern_ids_reference_existing_patterns(self) -> None:
        known = {p.id for p in self.pattern_set.patterns}
        for case in self.cases:
            with self.subTest(case=case.id):
                for ref in case.pattern_ids:
                    self.assertIn(ref, known)

    def test_expected_outputs_use_only_allowed_placeholders(self) -> None:
        for case in self.cases:
            with self.subTest(case=case.id):
                stripped = case.expected
                for ph in ALLOWED_PLACEHOLDERS:
                    stripped = stripped.replace(ph, "")
                self.assertNotIn("[", stripped, case.expected)
                self.assertNotIn("]", stripped, case.expected)

    def test_inputs_and_expected_are_strings(self) -> None:
        for case in self.cases:
            with self.subTest(case=case.id):
                self.assertIsInstance(case.input, str)
                self.assertIsInstance(case.expected, str)


class EveryCasePassesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.pattern_set = load_patterns(PATTERNS_PATH)
        cls.cases = load_cases(
            CASES_PATH, frozenset(p.id for p in cls.pattern_set.patterns)
        )

    def test_all_cases_pass(self) -> None:
        failures = []
        for case in self.cases:
            if case.expect_failure:
                with self.subTest(case=case.id):
                    with self.assertRaises(ScrubFailedError):
                        scrub(case.input, self.pattern_set)
                continue
            actual = scrub(case.input, self.pattern_set)
            if actual != case.expected:
                failures.append((case.id, actual, case.expected))
        self.assertEqual(failures, [])

    def test_case_count_matches_coverage_claim(self) -> None:
        # 69 hand-computed cases: the 56-case v1.1.0 baseline plus 12 BD-95
        # regressions plus the DS-15 expectFailure fixture (BD-96 candidate).
        self.assertEqual(len(self.cases), 69)

    def test_digit_scripts_are_covered(self) -> None:
        blob = "".join(c.input for c in self.cases)
        self.assertIn("\u0660", blob)  # Arabic-Indic
        self.assertIn("\u06f0", blob)  # Persian
        self.assertIn("0", blob)  # ASCII
        self.assertIn("\u0966", blob)  # Devanagari (known gap)

    def test_diacritics_tatweel_emoji_and_unusual_spaces_are_covered(self) -> None:
        blob = "".join(c.input for c in self.cases)
        self.assertIn("\u064e", blob)  # fatha
        self.assertIn("\u0640", blob)  # tatweel
        self.assertIn("\U0001f600", blob)  # emoji
        self.assertIn("\u00a0", blob)  # no-break space

    def test_no_pii_and_long_inputs_are_covered(self) -> None:
        ids = {c.id for c in self.cases}
        self.assertIn("no_pii_input", ids)
        self.assertIn("long_input_without_pii", ids)
        self.assertIn("long_email_input", ids)

    def test_known_gap_cases_are_present(self) -> None:
        ids = {c.id for c in self.cases}
        self.assertIn("phone_devanagari_known_gap", ids)
        self.assertIn("email_unicode_local_known_gap", ids)
        self.assertIn("phone_parentheses_known_gap", ids)

    def test_bd95_cases_cover_arabic_and_english_pii_categories(self) -> None:
        ids = {case.id for case in self.cases}
        required = {
            "phone_local_mark_lrm_english", "phone_local_mark_rlm_arabic",
            "phone_intl_plus_mark_rlm_english", "phone_intl_plus_mark_lrm_arabic",
            "email_mark_lrm_english", "email_mark_rlm_arabic_context",
            "national_id_mark_rlo_english", "national_id_mark_rlo_arabic",
            "card_mark_word_joiner_english", "card_mark_zwj_arabic",
            "invisible_marks_adjacent_to_phone_preserved",
            "invisible_marks_without_pii_preserved",
        }
        self.assertTrue(required.issubset(ids))

    def test_scammer_and_victim_phones_are_both_redacted(self) -> None:
        case = next(c for c in self.cases if c.id == "phone_scammer_and_victim_both_redacted")
        actual = scrub(case.input, self.pattern_set)
        self.assertEqual(actual.count("[PHONE]"), 2)
        self.assertNotIn("01012345678", actual)
        self.assertNotIn("\u0662", actual)

    def test_scrub_is_deterministic_across_runs(self) -> None:
        for case in self.cases:
            with self.subTest(case=case.id):
                if case.expect_failure:
                    messages = []
                    for _ in range(2):
                        try:
                            scrub(case.input, self.pattern_set)
                        except ScrubFailedError as exc:
                            messages.append(str(exc))
                    self.assertEqual(len(messages), 2)
                    self.assertEqual(messages[0], messages[1])
                    continue
                self.assertEqual(
                    scrub(case.input, self.pattern_set),
                    scrub(case.input, self.pattern_set),
                )


class MalformedShippedFileTests(unittest.TestCase):
    def test_missing_file_is_a_contract_error(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(CONTRACT_DIR / "no-such-file.json")

    def test_shipped_files_are_utf8(self) -> None:
        for path in (PATTERNS_PATH, CASES_PATH):
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                self.assertTrue(raw.decode("utf-8"))  # raises if not UTF-8


if __name__ == "__main__":
    unittest.main()
