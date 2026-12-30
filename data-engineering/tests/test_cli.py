"""Areas 18-22: `pii-cases --json` behaviour (BD-91).

The real launcher is executed as a subprocess: no mocks are used, so these
tests exercise the same command line the handoff documents. No network,
no API keys, no Docker.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
DATA_ENGINEERING = TESTS_DIR.parent
REPO_ROOT = DATA_ENGINEERING.parent
CLI = DATA_ENGINEERING / "pii-cases"
PATTERNS = DATA_ENGINEERING / "contracts" / "pii" / "patterns.json"
CASES = DATA_ENGINEERING / "contracts" / "pii" / "cases.json"

SENTINEL = "LEAKCHECK_INPUT_SENTINEL_9f3a"


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(cwd or REPO_ROOT),
        timeout=120,
    )


def write_json(path: Path, obj: object) -> Path:
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    return path


class CliSuccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.proc = run_cli("--json", "--patterns", str(PATTERNS), "--cases", str(CASES))

    def test_exit_code_zero(self) -> None:
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr)

    def test_stderr_is_empty_on_success(self) -> None:
        self.assertEqual(self.proc.stderr, "")

    def test_stdout_is_exactly_one_json_object(self) -> None:
        payload = json.loads(self.proc.stdout)
        self.assertIsInstance(payload, dict)
        # nothing before or after the JSON document
        self.assertEqual(self.proc.stdout.strip(), json.dumps(payload, ensure_ascii=False))

    def test_top_level_shape_matches_bd91(self) -> None:
        payload = json.loads(self.proc.stdout)
        self.assertEqual(
            set(payload), {"patternsVersion", "total", "passed", "failed", "results"}
        )

    def test_summary_counts(self) -> None:
        payload = json.loads(self.proc.stdout)
        self.assertEqual(payload["total"], len(payload["results"]))
        self.assertEqual(payload["passed"] + payload["failed"], payload["total"])
        self.assertEqual(payload["failed"], 0)
        self.assertEqual(payload["passed"], payload["total"])

    def test_patterns_version_matches_the_file(self) -> None:
        payload = json.loads(self.proc.stdout)
        source = json.loads(PATTERNS.read_text(encoding="utf-8"))
        self.assertEqual(payload["patternsVersion"], source["version"])

    def test_every_result_has_exactly_the_three_fields(self) -> None:
        payload = json.loads(self.proc.stdout)
        for item in payload["results"]:
            self.assertEqual(set(item), {"id", "actual", "pass"})
            self.assertIsInstance(item["id"], str)
            self.assertIsInstance(item["actual"], str)
            self.assertIsInstance(item["pass"], bool)

    def test_results_are_in_cases_order(self) -> None:
        payload = json.loads(self.proc.stdout)
        cases = json.loads(CASES.read_text(encoding="utf-8"))
        self.assertEqual(
            [r["id"] for r in payload["results"]], [c["id"] for c in cases]
        )

    def test_every_case_passed(self) -> None:
        payload = json.loads(self.proc.stdout)
        failed = [r["id"] for r in payload["results"] if not r["pass"]]
        self.assertEqual(failed, [])

    def test_repeated_runs_are_identical(self) -> None:
        again = run_cli("--json", "--patterns", str(PATTERNS), "--cases", str(CASES))
        self.assertEqual(again.returncode, 0)
        self.assertEqual(again.stdout, self.proc.stdout)

    def test_default_paths_from_repository_root(self) -> None:
        proc = run_cli("--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["failed"], 0)


class CliFailedCaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = Path(self._tmp.name)

    def _cases_with_wrong_expectation(self) -> Path:
        return write_json(
            self.tmpdir / "cases.json",
            [{"id": "deliberately_wrong", "input": SENTINEL, "expected": "nope", "patternIds": []}],
        )

    def test_exit_code_one_and_full_json_is_printed(self) -> None:
        cases = self._cases_with_wrong_expectation()
        proc = run_cli("--json", "--patterns", str(PATTERNS), "--cases", str(cases))
        self.assertEqual(proc.returncode, 1)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["failed"], 1)
        self.assertEqual(payload["passed"], 0)
        self.assertEqual(len(payload["results"]), 1)
        self.assertFalse(payload["results"][0]["pass"])

    def test_stderr_is_empty_on_failed_cases(self) -> None:
        cases = self._cases_with_wrong_expectation()
        proc = run_cli("--json", "--patterns", str(PATTERNS), "--cases", str(cases))
        self.assertEqual(proc.stderr, "")

    def test_partial_failure_keeps_all_results(self) -> None:
        cases = write_json(
            self.tmpdir / "cases.json",
            [
                {"id": "good", "input": "nothing here", "expected": "nothing here", "patternIds": []},
                {"id": "bad", "input": "nothing here", "expected": "changed", "patternIds": []},
            ],
        )
        proc = run_cli("--json", "--patterns", str(PATTERNS), "--cases", str(cases))
        self.assertEqual(proc.returncode, 1)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["total"], 2)
        self.assertEqual(payload["passed"], 1)
        self.assertEqual(payload["failed"], 1)
        self.assertEqual([r["id"] for r in payload["results"]], ["good", "bad"])


class CliExpectFailureTests(unittest.TestCase):
    """DS-15: expectFailure passes only on the canonical scrub failure."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = Path(self._tmp.name)

    def _cases(self, doc) -> Path:
        return write_json(self.tmpdir / "cases.json", doc)

    def test_expected_failure_passes_with_canonical_actual(self) -> None:
        cases = self._cases([
            {"id": "ds15", "input": "29901011234567", "expected": "",
             "patternIds": ["phone_eg_local"], "expectFailure": True},
            {"id": "fine", "input": "call 01012345678",
             "expected": "call [PHONE]", "patternIds": ["phone_eg_local"]},
        ])
        proc = run_cli("--json", "--patterns", str(PATTERNS), "--cases", str(cases))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual((payload["passed"], payload["failed"]), (2, 0))
        self.assertTrue(payload["results"][0]["pass"])
        self.assertEqual(payload["results"][0]["actual"], "scrub_failed: phone_eg_local")
        # No input value leaks into stdout.
        self.assertNotIn("29901011234567", proc.stdout)

    def test_successful_scrub_does_not_satisfy_expect_failure(self) -> None:
        cases = self._cases([
            {"id": "should_fail", "input": "call 01012345678", "expected": "",
             "patternIds": ["phone_eg_local"], "expectFailure": True},
        ])
        proc = run_cli("--json", "--patterns", str(PATTERNS), "--cases", str(cases))
        self.assertEqual(proc.returncode, 1)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["failed"], 1)
        self.assertFalse(payload["results"][0]["pass"])
        self.assertEqual(payload["results"][0]["actual"], "call [PHONE]")

    def test_unrelated_exception_never_satisfies_expect_failure(self) -> None:
        # Runner level: a non-ScrubFailedError propagates (the CLI turns
        # it into exit 2) — it must never be reported as a passing case.
        cases = self._cases([
            {"id": "ds15", "input": "29901011234567", "expected": "",
             "patternIds": ["phone_eg_local"], "expectFailure": True},
        ])
        from unittest import mock

        sys.path.insert(0, str(DATA_ENGINEERING))
        import pii.cli as cli_module

        with mock.patch.object(
            cli_module, "scrub", side_effect=ValueError("boom-no-content")
        ):
            with self.assertRaises(ValueError):
                cli_module.run(str(PATTERNS), str(cases))


class CliConfigurationErrorTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = Path(self._tmp.name)

    def assert_exit_2_empty_stdout(self, proc: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(proc.returncode, 2, proc.stderr)
        self.assertEqual(proc.stdout, "")

    def test_missing_patterns_file(self) -> None:
        proc = run_cli(
            "--json",
            "--patterns",
            str(self.tmpdir / "missing.json"),
            "--cases",
            str(CASES),
        )
        self.assert_exit_2_empty_stdout(proc)
        self.assertIn("patterns", proc.stderr)

    def test_missing_cases_file(self) -> None:
        proc = run_cli(
            "--json",
            "--patterns",
            str(PATTERNS),
            "--cases",
            str(self.tmpdir / "missing.json"),
        )
        self.assert_exit_2_empty_stdout(proc)
        self.assertIn("cases", proc.stderr)

    def test_invalid_json_file(self) -> None:
        bad = self.tmpdir / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        proc = run_cli("--json", "--patterns", str(bad), "--cases", str(CASES))
        self.assert_exit_2_empty_stdout(proc)

    def test_schema_error_file(self) -> None:
        bad = write_json(self.tmpdir / "bad.json", {"version": "1.0.0"})
        proc = run_cli("--json", "--patterns", str(bad), "--cases", str(CASES))
        self.assert_exit_2_empty_stdout(proc)

    def test_missing_json_flag(self) -> None:
        proc = run_cli("--patterns", str(PATTERNS), "--cases", str(CASES))
        self.assert_exit_2_empty_stdout(proc)
        self.assertIn("--json", proc.stderr)

    def test_no_arguments_at_all(self) -> None:
        proc = run_cli()
        self.assert_exit_2_empty_stdout(proc)
        self.assertIn("usage", proc.stderr.lower())

    def test_unknown_argument(self) -> None:
        proc = run_cli("--json", "--verbose")
        self.assert_exit_2_empty_stdout(proc)
        self.assertIn("--verbose", proc.stderr)

    def test_missing_value_for_option(self) -> None:
        proc = run_cli("--json", "--patterns")
        self.assert_exit_2_empty_stdout(proc)

    def test_missing_value_for_equals_form(self) -> None:
        proc = run_cli("--json", "--cases=")
        self.assert_exit_2_empty_stdout(proc)

    def test_duplicate_option(self) -> None:
        proc = run_cli("--json", "--patterns", "a.json", "--patterns", "b.json")
        self.assert_exit_2_empty_stdout(proc)

    def test_equals_form_is_accepted(self) -> None:
        proc = run_cli(
            "--json",
            f"--patterns={PATTERNS}",
            f"--cases={CASES}",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["failed"], 0)


class CliLeakTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmpdir = Path(self._tmp.name)

    def test_failed_case_stdout_contains_only_the_contract_json(self) -> None:
        cases = write_json(
            self.tmpdir / "cases.json",
            [{"id": "c1", "input": SENTINEL, "expected": "different", "patternIds": []}],
        )
        proc = run_cli("--json", "--patterns", str(PATTERNS), "--cases", str(cases))
        self.assertEqual(proc.returncode, 1)
        json.loads(proc.stdout)  # must parse: no diagnostics mixed into stdout
        self.assertNotIn(SENTINEL, proc.stderr)
        self.assertEqual(proc.stderr, "")

    def test_configuration_error_does_not_echo_the_input(self) -> None:
        cases = write_json(
            self.tmpdir / "cases.json",
            [
                {
                    "id": "c1",
                    "input": SENTINEL,
                    "expected": SENTINEL,
                    "patternIds": ["ghost_pattern"],
                }
            ],
        )
        proc = run_cli("--json", "--patterns", str(PATTERNS), "--cases", str(cases))
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        self.assertNotIn(SENTINEL, proc.stderr)
        self.assertIn("ghost_pattern", proc.stderr)

    def test_usage_error_does_not_echo_paths_with_input_content(self) -> None:
        proc = run_cli("--json", "--cases", SENTINEL)
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn(SENTINEL, proc.stdout)
        # the path is a CLI argument, not file content; it may appear on stderr
        self.assertEqual(proc.stdout, "")


if __name__ == "__main__":
    unittest.main()
