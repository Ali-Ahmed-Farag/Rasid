"""Test model asset validation using fictional metadata."""

import unittest

from rasid_ai.embeddings_config import EmbeddingsConfig
from rasid_ai.model_assets import (
    ModelAssetError,
    validate_model_asset,
)


class ModelAssetTests(unittest.TestCase):

    def setUp(self):
        self.revision = "a" * 40

        self.config = EmbeddingsConfig(
            model_id="fictional/test-model",
            model_slug="test-model",
            vector_size=3,
            version=self.revision,
        )

        self.document = {
            "modelId": "fictional/test-model",
            "revision": self.revision,
            "modelSlug": "test-model",
            "license": "MIT",
        }

    def test_valid_metadata(self):
        asset = validate_model_asset(
            self.document, self.config
        )
        self.assertEqual(asset.revision, self.revision)
        self.assertEqual(asset.model_id, self.config.model_id)
        self.assertEqual(asset.license_id, "MIT")

    def test_missing_fields(self):
        for key in self.document:
            with self.subTest(key=key):
                document = dict(self.document)
                del document[key]
                with self.assertRaises(ModelAssetError):
                    validate_model_asset(document, self.config)

    def test_unknown_fields(self):
        document = dict(self.document, token="synthetic")
        with self.assertRaises(ModelAssetError):
            validate_model_asset(document, self.config)

    def test_unpinned_revisions(self):
        for revision in ("main", "latest", "abc", "", None):
            with self.subTest(revision=revision):
                document = dict(
                    self.document, revision=revision
                )
                with self.assertRaises(ModelAssetError):
                    validate_model_asset(document, self.config)

    def test_invalid_model_identifiers(self):
        for model_id in (
            "../model",
            "/absolute/model",
            "owner/../../model",
            "https://example.org/model",
            "owner\\model",
        ):
            with self.subTest(model_id=model_id):
                document = dict(
                    self.document, modelId=model_id
                )
                with self.assertRaises(ModelAssetError):
                    validate_model_asset(document, self.config)

    def test_invalid_model_slugs(self):
        for slug in ("../model", "/model", "", "MODEL"):
            with self.subTest(slug=slug):
                document = dict(
                    self.document, modelSlug=slug
                )
                with self.assertRaises(ModelAssetError):
                    validate_model_asset(document, self.config)

    def test_invalid_license_metadata(self):
        for license_id in ("", None, "../license", "a\nb"):
            with self.subTest(license_id=license_id):
                document = dict(
                    self.document, license=license_id
                )
                with self.assertRaises(ModelAssetError):
                    validate_model_asset(document, self.config)

    def test_shared_configuration_mismatch(self):
        changes = (
            {"modelId": "fictional/other-model"},
            {"modelSlug": "other-model"},
            {"revision": "b" * 40},
        )

        for change in changes:
            with self.subTest(change=change):
                document = dict(self.document, **change)
                with self.assertRaises(ModelAssetError):
                    validate_model_asset(document, self.config)

    def test_input_metadata_is_not_modified(self):
        original = dict(self.document)
        validate_model_asset(self.document, self.config)
        self.assertEqual(self.document, original)

    def test_invalid_document_types(self):
        for document in (None, [], "", 1):
            with self.subTest(document=document):
                with self.assertRaises(ModelAssetError):
                    validate_model_asset(document, self.config)


if __name__ == "__main__":
    unittest.main(verbosity=2)
