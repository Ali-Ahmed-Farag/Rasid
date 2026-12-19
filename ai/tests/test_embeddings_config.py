"""Test shared configuration parsing and dimension validation."""

import json
import tempfile
import unittest
from pathlib import Path

from rasid_ai.embeddings_config import (
    EmbeddingsConfigError,
    load_embeddings_config,
    verify_vector_size,
)


class EmbeddingsConfigTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "embeddings.json"

    def write_document(self, document):
        self.path.write_text(json.dumps(document), encoding="utf-8")

    def test_reads_established_fields_without_changing_file(self):
        self.write_document({
            "modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional-test-model",
            "vectorSize": 3,
            "additionalSharedField": "preserved",
        })
        original = self.path.read_bytes()
        config = load_embeddings_config(self.path)
        self.assertEqual(config.model_slug, "fictional-test-model")
        self.assertEqual(config.vector_size, 3)
        self.assertEqual(self.path.read_bytes(), original)

    def test_missing_and_malformed_files_fail(self):
        with self.assertRaises(EmbeddingsConfigError):
            load_embeddings_config(self.path)
        self.path.write_text("{invalid", encoding="utf-8")
        with self.assertRaises(EmbeddingsConfigError):
            load_embeddings_config(self.path)

    def test_invalid_configuration_fields_fail(self):
        documents = [
            [],
            {},
            {"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "", "vectorSize": 3},
            {"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": " ", "vectorSize": 3},
            {"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": 123, "vectorSize": 3},
            {"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional", "vectorSize": True},
            {"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional", "vectorSize": 0},
            {"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional", "vectorSize": -1},
            {"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional", "vectorSize": "3"},
        ]
        for document in documents:
            with self.subTest(document=document):
                self.write_document(document)
                with self.assertRaises(EmbeddingsConfigError):
                    load_embeddings_config(self.path)

    def test_matching_dimensions_pass(self):
        self.write_document({"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional", "vectorSize": 3})
        verify_vector_size(load_embeddings_config(self.path), 3)

    def test_mismatched_and_invalid_dimensions_fail(self):
        self.write_document({"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional", "vectorSize": 3})
        config = load_embeddings_config(self.path)
        for actual_size in (4, 0, -1, True, "3"):
            with self.subTest(actual_size=actual_size):
                with self.assertRaises(EmbeddingsConfigError):
                    verify_vector_size(config, actual_size)


if __name__ == "__main__":
    unittest.main(verbosity=2)
