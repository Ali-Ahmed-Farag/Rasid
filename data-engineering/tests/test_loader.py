"""Areas 1-4, 14, 16: contract file validation, placeholders, dialect, zero-length.

Standard library only (unittest). Temporary files are written under the
system temp directory; nothing is written into the repository.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pii.dialect import DialectError, RegexSyntaxError, validate_pattern_regex  # noqa: E402
from pii.loader import (  # noqa: E402
    ALLOWED_PLACEHOLDERS,
    ContractError,
    ZeroLengthPatternError,
    load_cases,
    load_patterns,
)

VALID_REGEX = "[A-Za-z]{3,6}"
VALID_DOC = {
    "version": "1.0.0",
    "normalization": ["digits_to_ascii", "strip_diacritics", "strip_tatweel", "strip_invisible_marks"],
    "patterns": [
        {"id": "p1", "regex": VALID_REGEX, "replacement": "[EMAIL]"},
        {"id": "p2", "regex": "01[0-9]{9}", "replacement": "[PHONE]"},
    ],
}


class TempFileMixin:
    def setUp(self) -> None:  # type: ignore[override]
        super().setUp()  # type: ignore[misc]
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = Path(self._tmp.name)

    def write(self, name: str, text: str) -> Path:
        path = self.tmpdir / name
        path.write_text(text, encoding="utf-8")
        return path

    def write_bytes(self, name: str, data: bytes) -> Path:
        path = self.tmpdir / name
        path.write_bytes(data)
        return path

    def write_doc(self, name: str, doc: object) -> Path:
        return self.write(name, json.dumps(doc, ensure_ascii=False))


class PatternsSchemaTests(TempFileMixin, unittest.TestCase):
    def test_valid_document_loads(self) -> None:
        ps = load_patterns(self.write_doc("p.json", VALID_DOC))
        self.assertEqual(ps.version, "1.0.0")
        self.assertEqual([p.id for p in ps.patterns], ["p1", "p2"])

    def test_missing_file_raises(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self.tmpdir / "does-not-exist.json")

    def test_missing_path_string_raises(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(str(self.tmpdir / "missing.json"))

    def test_invalid_json_raises(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self.write("bad.json", "{not json"))

    def test_invalid_utf8_raises(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self.write_bytes("bin.json", b'{"version": "\xff\xfe"}'))

    def test_json_array_instead_of_object_raises(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self.write_doc("p.json", []))

    def test_missing_required_key_raises(self) -> None:
        doc = dict(VALID_DOC)
        del doc["normalization"]
        with self.assertRaises(ContractError) as ctx:
            load_patterns(self.write_doc("p.json", doc))
        self.assertIn("normalization", ctx.exception.message)

    def test_unknown_key_raises(self) -> None:
        doc = dict(VALID_DOC)
        doc["flags"] = "(?i)"
        with self.assertRaises(ContractError) as ctx:
            load_patterns(self.write_doc("p.json", doc))
        self.assertIn("flags", ctx.exception.message)

    def test_pattern_with_extra_field_raises(self) -> None:
        doc = json.loads(json.dumps(VALID_DOC))
        doc["patterns"][0]["flags"] = "(?i)"
        with self.assertRaises(ContractError):
            load_patterns(self.write_doc("p.json", doc))

    def test_pattern_missing_field_raises(self) -> None:
        doc = json.loads(json.dumps(VALID_DOC))
        del doc["patterns"][0]["replacement"]
        with self.assertRaises(ContractError):
            load_patterns(self.write_doc("p.json", doc))

    def test_empty_patterns_array_raises(self) -> None:
        doc = dict(VALID_DOC)
        doc["patterns"] = []
        with self.assertRaises(ContractError):
            load_patterns(self.write_doc("p.json", doc))

    def test_duplicate_pattern_id_raises(self) -> None:
        doc = json.loads(json.dumps(VALID_DOC))
        doc["patterns"][1]["id"] = "p1"
        with self.assertRaises(ContractError) as ctx:
            load_patterns(self.write_doc("p.json", doc))
        self.assertIn("duplicate", ctx.exception.message)

    def test_empty_version_raises(self) -> None:
        doc = dict(VALID_DOC)
        doc["version"] = "  "
        with self.assertRaises(ContractError):
            load_patterns(self.write_doc("p.json", doc))

    def test_pattern_order_is_preserved(self) -> None:
        doc = json.loads(json.dumps(VALID_DOC))
        doc["patterns"] = list(reversed(doc["patterns"]))
        ps = load_patterns(self.write_doc("p.json", doc))
        self.assertEqual([p.id for p in ps.patterns], ["p2", "p1"])


class NormalizationValidationTests(TempFileMixin, unittest.TestCase):
    def _doc_with(self, normalization: object) -> Path:
        doc = dict(VALID_DOC)
        doc["normalization"] = normalization
        return self.write_doc("p.json", doc)

    def test_contract_order_accepted(self) -> None:
        ps = load_patterns(self._doc_with(["digits_to_ascii", "strip_diacritics", "strip_tatweel", "strip_invisible_marks"]))
        self.assertEqual(len(ps.patterns), 2)

    def test_unknown_step_rejected(self) -> None:
        with self.assertRaises(ContractError) as ctx:
            load_patterns(self._doc_with(["digits_to_ascii", "strip_diacritics", "lowercase"]))
        self.assertIn("normalization", ctx.exception.message)

    def test_legacy_three_step_order_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with(["digits_to_ascii", "strip_diacritics", "strip_tatweel"]))

    def test_wrong_order_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with(["strip_tatweel", "strip_diacritics", "digits_to_ascii"]))

    def test_missing_step_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with(["digits_to_ascii", "strip_diacritics"]))

    def test_extra_step_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(
                self._doc_with(
                    ["digits_to_ascii", "strip_diacritics", "strip_tatweel", "unify_alef"]
                )
            )

    def test_non_list_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with("digits_to_ascii"))


class PlaceholderValidationTests(TempFileMixin, unittest.TestCase):
    def _doc_with_replacement(self, replacement: object) -> Path:
        doc = json.loads(json.dumps(VALID_DOC))
        doc["patterns"][0]["replacement"] = replacement
        return self.write_doc("p.json", doc)

    def test_closed_allow_list(self) -> None:
        self.assertEqual(
            ALLOWED_PLACEHOLDERS,
            ("[EMAIL]", "[PHONE]", "[ID]", "[ACCOUNT]", "[CARD]", "[ADDRESS]", "[TOKEN]", "[SECRET]"),
        )

    def test_every_allowed_placeholder_accepted(self) -> None:
        for ph in ALLOWED_PLACEHOLDERS:
            with self.subTest(placeholder=ph):
                ps = load_patterns(self._doc_with_replacement(ph))
                self.assertEqual(ps.patterns[0].replacement, ph)

    def test_numbered_placeholder_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with_replacement("[EMAIL_1]"))

    def test_unknown_placeholder_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with_replacement("[SSN]"))

    def test_lowercase_placeholder_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with_replacement("[email]"))

    def test_missing_brackets_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with_replacement("EMAIL"))

    def test_empty_placeholder_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with_replacement("[]"))

    def test_two_placeholders_in_one_pattern_rejected(self) -> None:
        with self.assertRaises(ContractError):
            load_patterns(self._doc_with_replacement("[EMAIL][PHONE]"))


class ZeroLengthLoadTests(TempFileMixin, unittest.TestCase):
    def _doc_with_regex(self, regex: str) -> Path:
        doc = json.loads(json.dumps(VALID_DOC))
        doc["patterns"][0]["regex"] = regex
        return self.write_doc("p.json", doc)

    def test_star_quantifier_rejected(self) -> None:
        with self.assertRaises(ZeroLengthPatternError) as ctx:
            load_patterns(self._doc_with_regex("a*"))
        self.assertEqual(ctx.exception.pattern_id, "p1")
        # BD-93: the message contains the pattern id only
        self.assertEqual(ctx.exception.message, "p1")

    def test_optional_quantifier_rejected(self) -> None:
        with self.assertRaises(ZeroLengthPatternError):
            load_patterns(self._doc_with_regex("x?"))

    def test_empty_repetition_rejected(self) -> None:
        with self.assertRaises(ZeroLengthPatternError):
            load_patterns(self._doc_with_regex("[0-9]*"))

    def test_alternation_with_empty_branch_rejected(self) -> None:
        with self.assertRaises(ZeroLengthPatternError):
            load_patterns(self._doc_with_regex("abc|"))

    def test_matching_pattern_accepted(self) -> None:
        ps = load_patterns(self._doc_with_regex("a+"))
        self.assertEqual(len(ps.patterns), 2)


class DialectValidationTests(unittest.TestCase):
    def test_valid_pattern_accepted(self) -> None:
        validate_pattern_regex("ok", "(?i)(?:abc|دف)[ ]{2,4}[0-9]{6,20}")

    def test_python_re_compiles(self) -> None:
        import re

        re.compile("(?i)(?:abc|دف)[ ]{2,4}[0-9]{6,20}")

    def test_forbidden_constructs_are_rejected(self) -> None:
        cases = [
            ("(?=abc)", "lookahead"),
            ("(?!abc)", "lookahead"),
            ("(?<=abc)", "lookbehind"),
            ("(?<!abc)", "lookbehind"),
            ("(a)\\1", "backreference"),
            ("(?>(a))", "atomic group"),
            ("(a)*+", "possessive"),
            ("(a){2,}+", "possessive"),
            ("(?(1)a|b)", "conditional"),
            ("(?<name>a)", "lookbehind"),
            ("(?P<name>a)", "named group"),
            ("a\\p{L}", "Unicode class"),
            ("a\\P{L}", "Unicode class"),
            ("a\\Z", "end anchor"),
            ("a$", "end anchor"),
            ("a\\b", "boundary"),
            ("a\\B", "boundary"),
            ("a\\d", "shorthand"),
            ("a\\s", "shorthand"),
            ("a\\w", "shorthand"),
            ("a\\D", "shorthand"),
            ("a\\S", "shorthand"),
            ("a\\W", "shorthand"),
            ("a\\k<x>", "named backreference"),
            ("(?m)a", "inline flags"),
            ("(?s)a", "inline flags"),
            ("(?x)a", "inline flags"),
        ]
        for regex, needle in cases:
            with self.subTest(regex=regex):
                with self.assertRaises(DialectError) as ctx:
                    validate_pattern_regex("pid", regex)
                self.assertIn(needle, ctx.exception.construct)
                self.assertEqual(ctx.exception.pattern_id, "pid")

    def test_error_message_never_echoes_the_regex(self) -> None:
        with self.assertRaises(DialectError) as ctx:
            validate_pattern_regex("pid", "secret-value-should-not-appear=(?=x)")
        self.assertNotIn("secret-value", str(ctx.exception))
        self.assertNotIn("(?=", str(ctx.exception))

    def test_invalid_python_syntax_reported_without_text(self) -> None:
        with self.assertRaises(RegexSyntaxError) as ctx:
            validate_pattern_regex("pid", "(unclosed")
        self.assertEqual(ctx.exception.pattern_id, "pid")
        self.assertNotIn("unclosed", str(ctx.exception))

    def test_character_class_content_is_not_mistaken_for_constructs(self) -> None:
        # `$`, `]`, `(` inside a class are literal and must not be rejected
        validate_pattern_regex("pid", "[a$](x)[)]")

    def test_possessive_after_class_not_flagged(self) -> None:
        # regression: `[ab]+` must not be read as a possessive quantifier
        validate_pattern_regex("pid", "[ab]+")

    def test_leading_bare_i_flag_accepted(self) -> None:
        validate_pattern_regex("pid", "(?i)abc[0-9]{2}")

    def test_non_leading_i_flag_rejected(self) -> None:
        for regex in ("a(?i)b", "ab(?i)", "(?:x)(?i)y", "(?i)a(?i)b"):
            with self.subTest(regex=regex):
                with self.assertRaises(DialectError) as ctx:
                    validate_pattern_regex("pid", regex)
                self.assertIn("leading", ctx.exception.construct)

    def test_i_flag_inside_character_class_is_literal(self) -> None:
        # `(?i)` inside a class is literal text, not a flag group
        validate_pattern_regex("pid", "[(?i)]abc")

    def test_escaped_paren_i_is_literal(self) -> None:
        validate_pattern_regex("pid", r"\(?i\)abc")

    def test_comment_group_rejected(self) -> None:
        # `(?#...)` is Python-only; .NET Regex does not support it
        with self.assertRaises(DialectError) as ctx:
            validate_pattern_regex("pid", "(?#comment)abc")
        self.assertIn("comment", ctx.exception.construct)

    def test_comment_syntax_inside_character_class_is_literal(self) -> None:
        validate_pattern_regex("pid", "[(?#)]abc")


class CasesSchemaTests(TempFileMixin, unittest.TestCase):
    KNOWN = frozenset({"p1", "p2"})

    def _cases(self, cases: object) -> Path:
        return self.write_doc("c.json", cases)

    def test_valid_cases_load_in_order(self) -> None:
        doc = [
            {"id": "c2", "input": "b", "expected": "b", "patternIds": []},
            {"id": "c1", "input": "a", "expected": "a", "patternIds": ["p1"]},
        ]
        cases = load_cases(self._cases(doc), self.KNOWN)
        self.assertEqual([c.id for c in cases], ["c2", "c1"])

    def test_missing_file_raises(self) -> None:
        with self.assertRaises(ContractError):
            load_cases(self.tmpdir / "nope.json", self.KNOWN)

    def test_invalid_json_raises(self) -> None:
        with self.assertRaises(ContractError):
            load_cases(self.write("c.json", "["), self.KNOWN)

    def test_object_instead_of_array_raises(self) -> None:
        with self.assertRaises(ContractError):
            load_cases(self._cases({"id": "c1"}), self.KNOWN)

    def test_empty_array_raises(self) -> None:
        with self.assertRaises(ContractError):
            load_cases(self._cases([]), self.KNOWN)

    def test_missing_field_raises(self) -> None:
        doc = [{"id": "c1", "input": "a", "patternIds": []}]
        with self.assertRaises(ContractError):
            load_cases(self._cases(doc), self.KNOWN)

    def test_unknown_field_raises(self) -> None:
        doc = [{"id": "c1", "input": "a", "expected": "a", "patternIds": [], "note": "x"}]
        with self.assertRaises(ContractError):
            load_cases(self._cases(doc), self.KNOWN)

    def test_duplicate_case_id_raises(self) -> None:
        doc = [
            {"id": "c1", "input": "a", "expected": "a", "patternIds": []},
            {"id": "c1", "input": "b", "expected": "b", "patternIds": []},
        ]
        with self.assertRaises(ContractError):
            load_cases(self._cases(doc), self.KNOWN)

    def test_non_string_input_raises(self) -> None:
        doc = [{"id": "c1", "input": 5, "expected": "a", "patternIds": []}]
        with self.assertRaises(ContractError):
            load_cases(self._cases(doc), self.KNOWN)

    def test_non_string_expected_raises(self) -> None:
        doc = [{"id": "c1", "input": "a", "expected": None, "patternIds": []}]
        with self.assertRaises(ContractError):
            load_cases(self._cases(doc), self.KNOWN)

    def test_pattern_ids_must_reference_known_patterns(self) -> None:
        doc = [{"id": "c1", "input": "a", "expected": "a", "patternIds": ["ghost"]}]
        with self.assertRaises(ContractError) as ctx:
            load_cases(self._cases(doc), self.KNOWN)
        self.assertIn("ghost", ctx.exception.message)

    def test_pattern_ids_must_be_a_list(self) -> None:
        doc = [{"id": "c1", "input": "a", "expected": "a", "patternIds": "p1"}]
        with self.assertRaises(ContractError):
            load_cases(self._cases(doc), self.KNOWN)

    def test_empty_pattern_ids_allowed(self) -> None:
        doc = [{"id": "c1", "input": "a", "expected": "a", "patternIds": []}]
        cases = load_cases(self._cases(doc), self.KNOWN)
        self.assertEqual(cases[0].pattern_ids, ())

    def test_expect_failure_defaults_false_and_true_parses(self) -> None:
        doc = [
            {"id": "plain", "input": "a", "expected": "a", "patternIds": []},
            {"id": "will_fail", "input": "29901011234567", "expected": "",
             "patternIds": ["p1"], "expectFailure": True},
        ]
        cases = load_cases(self._cases(doc), self.KNOWN)
        self.assertFalse(cases[0].expect_failure)
        self.assertTrue(cases[1].expect_failure)

    def test_expect_failure_must_be_a_real_boolean(self) -> None:
        for bad in (1, 0, "true", None, []):
            with self.subTest(expectFailure=bad):
                doc = [{"id": "c1", "input": "a", "expected": "a",
                        "patternIds": [], "expectFailure": bad}]
                with self.assertRaises(ContractError):
                    load_cases(self._cases(doc), self.KNOWN)


if __name__ == "__main__":
    unittest.main()
