"""Test environment parsing without real credentials or provider selection."""

import contextlib
import io
import unittest

from rasid_ai.settings import SettingsError, load_settings


class SettingsTests(unittest.TestCase):
    def test_defaults_do_not_select_provider_or_model(self):
        settings = load_settings({})
        self.assertIsNone(settings.llm_provider)
        self.assertIsNone(settings.llm_model)
        self.assertIsNone(settings.ai_service_key)
        self.assertEqual(settings.llm_token_budget, 6000)
        self.assertEqual(settings.llm_max_retries, 1)

    def test_injected_values_are_read_without_output(self):
        values = {
            "RASID_LLM_PROVIDER": "fictional-test-provider",
            "RASID_LLM_MODEL": "fictional-test-model",
            "RASID_LLM_API_KEY": "fictional-key-sentinel",
            "RASID_AI_SERVICE_KEY": "fictional-service-sentinel",
            "RASID_LLM_TOKEN_BUDGET": "5000",
            "RASID_LLM_MAX_RETRIES": "0",
        }
        output = io.StringIO()
        errors = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            settings = load_settings(values)

        self.assertEqual(settings.llm_provider, values["RASID_LLM_PROVIDER"])
        self.assertEqual(settings.llm_model, values["RASID_LLM_MODEL"])
        self.assertEqual(settings.llm_api_key, values["RASID_LLM_API_KEY"])
        self.assertEqual(settings.ai_service_key, values["RASID_AI_SERVICE_KEY"])
        self.assertEqual(settings.llm_token_budget, 5000)
        self.assertEqual(settings.llm_max_retries, 0)
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(errors.getvalue(), "")

        for value in values.values():
            self.assertNotIn(value, repr(settings))

    def test_invalid_numeric_values_are_rejected_without_echo(self):
        for name, value in (
            ("RASID_LLM_TOKEN_BUDGET", "fictional-sensitive-sentinel"),
            ("RASID_LLM_TOKEN_BUDGET", "0"),
            ("RASID_LLM_TOKEN_BUDGET", "-1"),
            ("RASID_LLM_MAX_RETRIES", "2"),
            ("RASID_LLM_MAX_RETRIES", "-1"),
        ):
            with self.subTest(variable=name):
                with self.assertRaises(SettingsError) as captured:
                    load_settings({name: value})
                self.assertNotIn(value, str(captured.exception))

    def test_optional_external_configuration(self):
        values = {
            "RASID_QDRANT_URL": "http://fictional-qdrant:6333",
            "RASID_PII_PATTERNS_PATH": "/fictional/pii-patterns.json",
            "RASID_FACTCHECK_API_KEY": "fictional-factcheck-key",
            "RASID_URLHAUS_AUTH_KEY": "fictional-urlhaus-key",
            "RASID_THREATFEED_DIR": "/fictional/feeds",
        }
        settings = load_settings(values)
        self.assertEqual(settings.qdrant_url, values["RASID_QDRANT_URL"])
        self.assertEqual(settings.pii_patterns_path, values["RASID_PII_PATTERNS_PATH"])
        self.assertEqual(settings.factcheck_api_key, values["RASID_FACTCHECK_API_KEY"])
        self.assertEqual(settings.urlhaus_auth_key, values["RASID_URLHAUS_AUTH_KEY"])
        self.assertEqual(settings.threatfeed_dir, values["RASID_THREATFEED_DIR"])

    def test_blank_optional_values_remain_unset(self):
        settings = load_settings({
            "RASID_LLM_PROVIDER": " ",
            "RASID_LLM_MODEL": "",
            "RASID_LLM_TOKEN_BUDGET": "",
        })
        self.assertIsNone(settings.llm_provider)
        self.assertIsNone(settings.llm_model)
        self.assertEqual(settings.llm_token_budget, 6000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
