"""Validate the draft model quality report contract."""

import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError


ROOT = Path(__file__).resolve().parents[1] / "contracts"


class ModelQualityContractTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(
            (ROOT / "model-quality-report.schema.json").read_text()
        )
        cls.validator = Draft202012Validator(
            cls.schema,
            format_checker=FormatChecker(),
        )

    def load_report(self, name="open"):
        path = ROOT / "examples" / f"model-quality-{name}.example.json"
        return json.loads(path.read_text())

    def assert_invalid(self, report):
        with self.assertRaises(ValidationError):
            self.validator.validate(report)

    def test_schema_is_valid(self):
        Draft202012Validator.check_schema(self.schema)

    def test_open_report(self):
        self.validator.validate(self.load_report("open"))

    def test_egy_report(self):
        self.validator.validate(self.load_report("egy"))

    def test_missing_required_fields(self):
        for field in self.schema["required"]:
            with self.subTest(field=field):
                report = self.load_report()
                del report[field]
                self.assert_invalid(report)

    def test_invalid_schema_version(self):
        for value in (0, 2, "1", True, None):
            with self.subTest(value=value):
                report = self.load_report()
                report["reportSchemaVersion"] = value
                self.assert_invalid(report)

    def test_invalid_model_version(self):
        for value in ("v1", "", "rasid-20261224-abc-r0"):
            with self.subTest(value=value):
                report = self.load_report()
                report["modelVersion"] = value
                self.assert_invalid(report)

    def test_valid_dataset_version(self):
        for value in (
            "a",
            "A",
            "0",
            "a" * 64,
            "dataset-v1.0_egy",
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
            "abcdefghijklmnopqrstuvwxyz",
            "0123456789._-",
        ):
            with self.subTest(value=value):
                report = self.load_report()
                report["datasetVersion"] = value
                self.validator.validate(report)

    def test_invalid_dataset_version_length(self):
        for value in ("", "a" * 65, "a" * 100):
            with self.subTest(value=value):
                report = self.load_report()
                report["datasetVersion"] = value
                self.assert_invalid(report)

    def test_invalid_dataset_version_characters(self):
        for value in (
            "dataset v1",
            "dataset/v1",
            "dataset@v1",
            "dataset:v1",
            "dataset+v1",
            "dataset#v1",
            "dataset\n",
            "dataset\r",
            "dataset\t",
            "\u0628\u064a\u0627\u0646\u0627\u062a",
            "dataset\U0001f600",
        ):
            with self.subTest(value=value):
                report = self.load_report()
                report["datasetVersion"] = value
                self.assert_invalid(report)

    def test_invalid_dataset_version_types(self):
        for value in (None, True, False, 1, 1.5, [], {}):
            with self.subTest(value=value):
                report = self.load_report()
                report["datasetVersion"] = value
                self.assert_invalid(report)

    def test_dataset_version_constraints_are_independent(self):
        report = self.load_report()
        report["datasetVersion"] = "dataset-v1"
        report["testSetVersion"] = "a" * 100
        self.validator.validate(report)

        report["datasetVersion"] = "a" * 65
        self.assert_invalid(report)

    def test_invalid_test_set_name(self):
        for value in ("Open", "Egy", "unknown", None):
            with self.subTest(value=value):
                report = self.load_report()
                report["testSetName"] = value
                self.assert_invalid(report)

    def test_invalid_timestamp(self):
        for value in (
            "2026-12-24",
            "2026-02-30T00:00:00Z",
            "2026-12-24T00:00:00+02:00",
        ):
            with self.subTest(value=value):
                report = self.load_report()
                report["evaluatedAt"] = value
                self.assert_invalid(report)

    def test_unknown_root_field(self):
        report = self.load_report()
        report["unexpected"] = True
        self.assert_invalid(report)

    def test_unknown_category(self):
        report = self.load_report()
        report["metrics"]["category"]["perClass"][0]["category"] = "Unknown"
        self.assert_invalid(report)

    def test_unsure_is_not_risk_label(self):
        report = self.load_report("egy")
        report["metrics"]["verdict"]["perClass"][0]["verdict"] = "Unsure"
        self.assert_invalid(report)

    def test_duplicate_classes(self):
        for name in ("category", "verdict"):
            with self.subTest(name=name):
                report = self.load_report("egy")
                classes = report["metrics"][name]["perClass"]
                classes[1] = copy.deepcopy(classes[0])
                self.assert_invalid(report)

    def test_missing_class(self):
        report = self.load_report()
        report["metrics"]["category"]["perClass"].pop()
        self.assert_invalid(report)

    def test_optional_verdict(self):
        report = self.load_report("egy")
        del report["metrics"]["verdict"]
        self.validator.validate(report)

    def test_required_category_and_unsure(self):
        for name in ("category", "unsure"):
            with self.subTest(name=name):
                report = self.load_report()
                del report["metrics"][name]
                self.assert_invalid(report)

    def test_invalid_class_metrics(self):
        for field in ("precision", "recall", "f1"):
            for value in (-0.1, 1.1, "0.8", True, None):
                with self.subTest(field=field, value=value):
                    report = self.load_report()
                    report["metrics"]["category"]["perClass"][0][field] = value
                    self.assert_invalid(report)

    def test_invalid_support(self):
        for value in (-1, 1.5, "10", True):
            with self.subTest(value=value):
                report = self.load_report()
                report["metrics"]["category"]["perClass"][0]["support"] = value
                self.assert_invalid(report)

    def test_invalid_aggregate_metrics(self):
        for field in ("macroF1", "weightedF1"):
            for value in (-0.1, 1.1):
                with self.subTest(field=field, value=value):
                    report = self.load_report()
                    report["metrics"]["category"][field] = value
                    self.assert_invalid(report)

    def test_invalid_matrix_dimensions(self):
        report = self.load_report()
        report["metrics"]["category"]["confusionMatrix"]["rows"].pop()
        self.assert_invalid(report)

    def test_invalid_matrix_cell(self):
        for value in (-1, 0.5, "8", True):
            with self.subTest(value=value):
                report = self.load_report()
                report["metrics"]["category"]["confusionMatrix"]["rows"][0][0] = value
                self.assert_invalid(report)

    def test_invalid_matrix_labels(self):
        report = self.load_report()
        report["metrics"]["category"]["confusionMatrix"]["labels"].reverse()
        self.assert_invalid(report)

    def test_invalid_unsure_metrics(self):
        for field in ("rate", "coverage"):
            for value in (-0.1, 1.1, "0.5", True):
                with self.subTest(field=field, value=value):
                    report = self.load_report()
                    report["metrics"]["unsure"][field] = value
                    self.assert_invalid(report)

    def test_optional_calibration(self):
        report = self.load_report()
        self.assertNotIn("calibration", report)
        self.validator.validate(report)

    def test_valid_calibration(self):
        report = self.load_report()
        report["calibration"] = [
            {"metric": "synthetic-calibration", "value": 0.1}
        ]
        self.validator.validate(report)

    def test_invalid_calibration(self):
        for value in ("0.1", None, True):
            with self.subTest(value=value):
                report = self.load_report()
                report["calibration"] = [
                    {"metric": "synthetic-calibration", "value": value}
                ]
                self.assert_invalid(report)

    def test_unknown_nested_field(self):
        report = self.load_report()
        report["metrics"]["category"]["unexpected"] = True
        self.assert_invalid(report)


if __name__ == "__main__":
    unittest.main()
