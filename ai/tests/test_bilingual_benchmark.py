"""Verify the synthetic bilingual benchmark runner."""

import json
import unittest

from scripts.benchmark_bilingual import (
    AR_SUMMARY,
    EN_SUMMARY,
    OCR_TEXT,
    TEXT,
    URL,
    MeasuringOfflineClient,
    make_contract,
    measure_scan,
    run_benchmark,
    synthetic_token_count,
)


class BilingualBenchmarkTests(
    unittest.IsolatedAsyncioTestCase
):

    async def test_synthetic_units_are_utf8_bytes(self):
        self.assertEqual(synthetic_token_count("abc"), 3)
        self.assertEqual(synthetic_token_count("ع"), 2)

    async def test_client_accounts_for_rendered_input(self):
        client = MeasuringOfflineClient({"fictional": True})

        reply = await client.complete(
            text="Synthetic input",
            max_output_tokens=1024,
        )

        self.assertEqual(client.calls, 1)
        self.assertEqual(
            reply.input_tokens,
            synthetic_token_count("Synthetic input"),
        )
        self.assertEqual(
            reply.output_tokens,
            synthetic_token_count(reply.text),
        )

    async def test_all_six_route_mode_groups(self):
        report = await run_benchmark(
            runs=1,
            warmup=0,
            budget_limit=20000,
            timeout_seconds=5,
        )

        self.assertEqual(len(report["groups"]), 6)

        self.assertEqual(
            {
                (group["route"], group["mode"])
                for group in report["groups"]
            },
            {
                (route, mode)
                for route in ("text", "link", "image")
                for mode in ("single", "bilingual")
            },
        )

        for group in report["groups"]:
            with self.subTest(group=group["route"]):
                self.assertEqual(group["scan_count"], 1)
                self.assertEqual(group["success_count"], 1)
                self.assertEqual(group["failure_count"], 0)
                self.assertEqual(group["contract_valid_count"], 1)

    async def test_warmup_is_excluded(self):
        report = await run_benchmark(
            runs=2,
            warmup=1,
            budget_limit=20000,
            timeout_seconds=5,
        )

        for group in report["groups"]:
            self.assertEqual(group["scan_count"], 2)

    async def test_budget_exhaustion_is_recorded(self):
        row = await measure_scan(
            "text",
            "bilingual",
            contract=make_contract("bilingual"),
            budget_limit=1,
            timeout_seconds=5,
        )

        self.assertEqual(row.outcome, "budget_exhausted")
        self.assertFalse(row.contract_valid)
        self.assertEqual(row.provider_calls, 0)
        self.assertEqual(row.charged_tokens, 0)

    async def test_successful_usage_matches_budget_charge(self):
        for mode in ("single", "bilingual"):
            row = await measure_scan(
                "text",
                mode,
                contract=make_contract(mode),
                budget_limit=20000,
                timeout_seconds=5,
            )

            self.assertEqual(row.outcome, "success")
            # Only Message Analyzer runs without evidence.
            self.assertEqual(row.provider_calls, 1)
            self.assertTrue(row.contract_valid)
            self.assertGreater(row.charged_tokens, 0)
            self.assertEqual(
                row.total_tokens, row.charged_tokens
            )

    async def test_link_without_evidence_skips_writer(self):
        row = await measure_scan(
            "link",
            "bilingual",
            contract=make_contract("bilingual"),
            budget_limit=20000,
            timeout_seconds=5,
        )

        self.assertEqual(row.outcome, "success")
        self.assertTrue(row.contract_valid)
        self.assertEqual(row.provider_calls, 0)
        self.assertEqual(row.total_tokens, 0)
        self.assertEqual(row.charged_tokens, 0)

    async def test_no_evidence_provider_accounting_all_modes(self):
        expected_calls = {
            "text": 1,
            "link": 0,
            "image": 1,
        }

        for route, calls in expected_calls.items():
            for mode in ("single", "bilingual"):
                with self.subTest(route=route, mode=mode):
                    row = await measure_scan(
                        route,
                        mode,
                        contract=make_contract(mode),
                        budget_limit=20000,
                        timeout_seconds=5,
                    )

                    self.assertEqual(row.outcome, "success")
                    self.assertTrue(row.contract_valid)
                    self.assertEqual(row.provider_calls, calls)
                    self.assertEqual(
                        row.total_tokens, row.charged_tokens
                    )

                    if calls == 0:
                        self.assertEqual(row.charged_tokens, 0)
                    else:
                        self.assertGreater(row.charged_tokens, 0)

    async def test_report_is_content_free_and_provisional(self):
        report = await run_benchmark(
            runs=1,
            warmup=0,
            budget_limit=20000,
            timeout_seconds=5,
        )

        serialized = json.dumps(
            report,
            ensure_ascii=False,
            allow_nan=False,
        )

        for value in (
            TEXT, URL, OCR_TEXT, AR_SUMMARY, EN_SUMMARY
        ):
            self.assertNotIn(value, serialized)

        self.assertEqual(
            report["token_unit"], "synthetic-utf8-byte"
        )
        self.assertEqual(
            report["measurement_status"], "provisional"
        )

        for field in (
            "real_provider_token_usage",
            "real_ocr",
            "real_embeddings",
            "real_network",
            "semantic_quality_evaluated",
            "production_acceptance",
        ):
            self.assertIs(report[field], False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
