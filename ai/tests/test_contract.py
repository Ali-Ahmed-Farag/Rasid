"""Validate the current OpenAPI contract and fictional response fixtures."""

import copy
import json
import unittest
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator, FormatChecker
from openapi_spec_validator import validate
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

AI_ROOT = Path(__file__).resolve().parents[1]
CONTRACT = yaml.safe_load((AI_ROOT / "openapi.yaml").read_text(encoding="utf-8"))
CONTRACT_URI = "urn:rasid:openapi"
REGISTRY = Registry().with_resource(
    CONTRACT_URI,
    Resource.from_contents(CONTRACT, default_specification=DRAFT202012),
)


def validator_for(schema):
    def resolve_local_references(value):
        if isinstance(value, dict):
            return {
                key: (
                    CONTRACT_URI + item
                    if key == "$ref"
                    and isinstance(item, str)
                    and item.startswith("#")
                    else resolve_local_references(item)
                )
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [resolve_local_references(item) for item in value]
        return value

    return Draft202012Validator(
        resolve_local_references(schema),
        registry=REGISTRY,
        format_checker=FormatChecker(),
    )


def component_validator(name):
    return validator_for({
        "$ref": f"{CONTRACT_URI}#/components/schemas/{name}",
    })


def fixture(name):
    return json.loads(
        (AI_ROOT / "stub-responses" / f"{name}.json").read_text(encoding="utf-8")
    )


class ContractTests(unittest.TestCase):
    def test_openapi_is_valid(self):
        validate(CONTRACT)

    def test_current_contract_and_routes(self):
        self.assertEqual(CONTRACT["info"]["version"], "1.0.0")
        self.assertEqual(set(CONTRACT["paths"]), {
            "/v1/health",
            "/v1/analyze/text",
            "/v1/analyze/link",
            "/v1/analyze/image",
        })
        self.assertEqual(
            CONTRACT["paths"]["/v1/health"]["get"]["security"], []
        )

    def test_success_fixtures(self):
        validator = component_validator("TextLinkResult")
        for name in ("safe", "suspicious", "dangerous", "unsure", "failed-agent"):
            with self.subTest(name=name):
                validator.validate(fixture(name))

    def test_empty_ocr_fixture(self):
        payload = fixture("empty-ocr")
        component_validator("ImageResult").validate(payload)
        self.assertEqual(payload["verdict"], "Unsure")
        self.assertIsNone(payload["category"])
        self.assertEqual(payload["confidence"], 0)
        self.assertEqual(payload["ocrText"], "")
        self.assertEqual(set(payload["agents"].values()), {"Skipped"})

    def test_every_required_result_field_is_enforced(self):
        original = fixture("safe")
        validator = component_validator("TextLinkResult")
        for field in CONTRACT["components"]["schemas"]["AnalysisResult"]["required"]:
            with self.subTest(field=field):
                payload = copy.deepcopy(original)
                del payload[field]
                self.assertFalse(validator.is_valid(payload))

    def test_invalid_result_values_are_rejected(self):
        validator = component_validator("TextLinkResult")
        mutations = [
            ("verdict", "Unknown"),
            ("category", None),
            ("confidence", -0.01),
            ("confidence", 1.01),
            ("summary", "x" * 281),
            ("summary", {"ar": "Draft only", "en": "Draft only"}),
            ("reasons", ["x" * 161]),
            ("reasons", ["reason"] * 6),
            ("ocrText", "Image-only field"),
        ]
        for field, value in mutations:
            with self.subTest(field=field, value=value):
                payload = fixture("safe")
                payload[field] = value
                self.assertFalse(validator.is_valid(payload))

    def test_agent_final_states(self):
        validator = component_validator("TextLinkResult")
        for state in ("Pending", "Running", "Unknown"):
            with self.subTest(state=state):
                payload = fixture("safe")
                payload["agents"]["messageAnalyzer"] = state
                self.assertFalse(validator.is_valid(payload))

    def test_source_url_policies(self):
        validator = component_validator("Source")
        cases = [
            ("ThreatFeed", "https://example.org/feed", True),
            ("ThreatFeed", None, False),
            ("FactCheck", None, True),
            ("FactCheck", "https://example.org/check", True),
            ("KnowledgeBase", None, True),
            ("KnowledgeBase", "https://example.org/claim", True),
            ("ModelAnalysis", None, True),
            ("ModelAnalysis", "https://example.org/", False),
            ("UserReports", None, True),
            ("UserReports", "https://example.org/", False),
        ]
        for source_type, url, expected in cases:
            with self.subTest(source_type=source_type, url=url):
                self.assertEqual(
                    validator.is_valid({
                        "type": source_type,
                        "title": (
                            "بلاغات مستخدمين مجهولي الهوية تمت مراجعتها"
                            if source_type == "UserReports"
                            else "Fictional source"
                        ),
                        "url": url,
                    }),
                    expected,
                )

    def test_error_fixtures_match_http_response_schemas(self):
        mappings = {
            "validation_error": ("400", "/v1/analyze/text"),
            "unauthorized": ("401", "/v1/analyze/text"),
            "file_too_large": ("413", "/v1/analyze/image"),
            "unsupported_media_type": ("415", "/v1/analyze/image"),
            "image_unsupported": ("422", "/v1/analyze/image"),
            "pii_scrub_failed": ("422", "/v1/analyze/text"),
            "rate_limited": ("429", "/v1/analyze/text"),
            "internal_error": ("500", "/v1/analyze/text"),
            "ai_unavailable": ("503", "/v1/analyze/text"),
            "ai_timeout": ("504", "/v1/analyze/text"),
        }
        expected_codes = set(
            CONTRACT["components"]["schemas"]["Error"]["properties"]["code"]["enum"]
        )
        self.assertEqual(set(mappings), expected_codes)

        for code, (status, path) in mappings.items():
            with self.subTest(code=code):
                response = CONTRACT["paths"][path]["post"]["responses"][status]
                if "$ref" in response:
                    response = CONTRACT["components"]["responses"][
                        response["$ref"].rsplit("/", 1)[1]
                    ]
                schema = response["content"]["application/json"]["schema"]
                validator = validator_for(schema)
                payload = fixture(f"error-{code}")
                validator.validate(payload)

                incorrect_code = copy.deepcopy(payload)
                incorrect_code["code"] = (
                    "unauthorized" if code != "unauthorized"
                    else "validation_error"
                )
                self.assertFalse(validator.is_valid(incorrect_code))

                missing_message = copy.deepcopy(payload)
                del missing_message["message"]
                self.assertFalse(validator.is_valid(missing_message))


if __name__ == "__main__":
    unittest.main(verbosity=2)
