"""Verify embedding identity fields and startup rejection with fictional assets."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from fastapi.testclient import TestClient

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.embeddings_config import (
    EmbeddingsConfigError,
    load_embeddings_config,
)


class EmbeddingsIdentityTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "embeddings.json"
        self.document = {
            "modelId": "fictional/model",
            "modelSlug": "fictional-model",
            "version": "fictional-revision",
            "vectorSize": 3,
        }

    def write(self, document):
        self.path.write_text(json.dumps(document), encoding="utf-8")

    def test_identity_and_extra_fields_preserve_file_bytes(self):
        document = dict(self.document, additionalSharedField={"retained": True})
        self.write(document)
        original = self.path.read_bytes()
        config = load_embeddings_config(self.path)
        self.assertEqual(config.model_id, document["modelId"])
        self.assertEqual(config.version, document["version"])
        self.assertEqual(config.model_slug, document["modelSlug"])
        self.assertEqual(config.vector_size, 3)
        self.assertEqual(self.path.read_bytes(), original)

    def test_each_established_field_is_required(self):
        for field in self.document:
            with self.subTest(field=field):
                document = dict(self.document)
                del document[field]
                self.write(document)
                with self.assertRaises(EmbeddingsConfigError):
                    load_embeddings_config(self.path)

    def test_invalid_identity_values_are_rejected_without_echo(self):
        for field in ("modelId", "version"):
            for value in (None, "", " \t\n", False, 3, [], {"PRIVATE": "VALUE"}):
                with self.subTest(field=field, kind=type(value).__name__):
                    document = dict(self.document)
                    document[field] = value
                    self.write(document)
                    with self.assertRaises(EmbeddingsConfigError) as caught:
                        load_embeddings_config(self.path)
                    self.assertNotIn("PRIVATE", str(caught.exception))
                    self.assertNotIn("VALUE", str(caught.exception))

    def test_slug_accepts_only_declared_ascii_characters(self):
        for slug in (
            "", " ", "Model", "model_name", "org/model",
            "model.name", "model\n", "model ", "نموذج", "ｍodel",
        ):
            with self.subTest(slug=slug):
                self.write(dict(self.document, modelSlug=slug))
                with self.assertRaises(EmbeddingsConfigError):
                    load_embeddings_config(self.path)
        self.write(dict(self.document, modelSlug="model-2"))
        self.assertEqual(load_embeddings_config(self.path).model_slug, "model-2")

    def test_invalid_config_stops_before_runtime_loader(self):
        for field in self.document:
            with self.subTest(field=field):
                document = dict(self.document)
                del document[field]
                self.write(document)
                loader = Mock(return_value=RuntimeState(3))
                app = create_app(self.path, loader, version="test-version")
                with self.assertRaises(EmbeddingsConfigError):
                    with TestClient(app):
                        self.fail("Invalid configuration must stop startup.")
                loader.assert_not_called()

    def test_runtime_receives_identity_and_health_contract_is_preserved(self):
        self.write(self.document)
        loader = Mock(return_value=RuntimeState(3, True, True, True, True))
        app = create_app(self.path, loader, version="test-version")
        with TestClient(app) as client:
            self.assertEqual(client.get("/v1/health").json(), {
                "status": "ok",
                "version": "test-version",
                "activeModel": "fictional-model",
            })
        config = loader.call_args.args[0]
        self.assertEqual(config.model_id, "fictional/model")
        self.assertEqual(config.version, "fictional-revision")


if __name__ == "__main__":
    unittest.main(verbosity=2)
