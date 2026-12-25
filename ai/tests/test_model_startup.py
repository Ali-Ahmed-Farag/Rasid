"""Verify model startup and health integration using synthetic assets."""

import hashlib
import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from rasid_ai.app import create_app
from rasid_ai.embeddings_config import load_embeddings_config
from rasid_ai.model_startup import (
    ModelStartupError,
    initialize_models,
)


class ModelStartupTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)
        self.model_root = self.root / "models"
        self.model_root.mkdir()

        self.revision = "a" * 40

        self.config_path = self.root / "embeddings.json"
        self.config_path.write_text(json.dumps({
            "modelId": "fictional/test-model",
            "modelSlug": "test-model",
            "version": self.revision,
            "vectorSize": 3,
        }))

        self.config = load_embeddings_config(
            self.config_path
        )

        self.snapshot = (
            self.model_root
            / f"test-model-{self.revision}"
        )

        self.snapshot.mkdir()

        content = b"fictional-model"

        self.weights = (
            self.snapshot / "model.safetensors"
        )

        self.weights.write_bytes(content)

        self.manifest_path = self.root / "manifest.json"

        self.manifest_path.write_text(json.dumps({
            "asset": {
                "modelId": "fictional/test-model",
                "modelSlug": "test-model",
                "revision": self.revision,
                "license": "MIT",
            },
            "files": {
                "model.safetensors": hashlib.sha256(
                    content
                ).hexdigest()
            },
        }))

        self.ocr_path = self.root / "tessdata"
        self.ocr_path.mkdir()

        checksums = {}

        for language in ("ara", "eng"):
            name = f"{language}.traineddata"
            data = f"fictional-{language}".encode()

            (self.ocr_path / name).write_bytes(data)

            checksums[name] = hashlib.sha256(
                data
            ).hexdigest()

        patcher = patch(
            "rasid_ai.model_startup.OCR_CHECKSUMS",
            checksums,
        )

        patcher.start()
        self.addCleanup(patcher.stop)

        self.encoder = Mock(
            return_value=[0.1, 0.2, 0.3]
        )

        self.factory = Mock(
            return_value=self.encoder
        )

        self.ocr_probe = Mock(return_value=True)

    def initialize(self, config=None):
        return initialize_models(
            config or self.config,
            manifest_path=self.manifest_path,
            model_root=self.model_root,
            ocr_path=self.ocr_path,
            embedding_factory=self.factory,
            ocr_probe=self.ocr_probe,
        )

    def make_app(self):
        return create_app(
            self.config_path,
            lambda config: self.initialize(config).runtime,
            version="synthetic-startup-test",
        )

    def test_verified_dependencies_initialize(self):
        result = self.initialize()

        self.assertTrue(
            result.runtime.embeddings_available
        )
        self.assertTrue(result.runtime.ocr_available)
        self.assertEqual(
            result.runtime.actual_vector_size, 3
        )

        self.ocr_probe.assert_called_once_with(
            self.ocr_path.resolve()
        )

    def test_uninitialized_external_dependencies(self):
        result = self.initialize()

        self.assertFalse(
            result.runtime.qdrant_available
        )
        self.assertFalse(
            result.runtime.provider_available
        )
        self.assertFalse(result.runtime.healthy)

    def test_health_reports_verified_model_slug(self):
        with TestClient(self.make_app()) as client:
            response = client.get("/v1/health")

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.json(), {
            "status": "degraded",
            "version": "synthetic-startup-test",
            "activeModel": "test-model",
        })

    def test_corrupted_embedding_refuses_startup(self):
        self.weights.write_bytes(b"corrupted")

        with self.assertRaises(ModelStartupError):
            with TestClient(self.make_app()):
                self.fail("Startup accepted corrupt weights.")

        self.factory.assert_not_called()

    def test_dimension_mismatch_refuses_startup(self):
        self.encoder.return_value = [0.1, 0.2]

        with self.assertRaises(ModelStartupError):
            with TestClient(self.make_app()):
                self.fail("Startup accepted invalid dimensions.")

    def test_missing_arabic_ocr_refuses_startup(self):
        (self.ocr_path / "ara.traineddata").unlink()

        with self.assertRaises(ModelStartupError):
            self.initialize()

        self.factory.assert_not_called()
        self.ocr_probe.assert_not_called()

    def test_missing_english_ocr_refuses_startup(self):
        (self.ocr_path / "eng.traineddata").unlink()

        with self.assertRaises(ModelStartupError):
            self.initialize()

        self.factory.assert_not_called()
        self.ocr_probe.assert_not_called()

    def test_failed_ocr_probe_refuses_startup(self):
        self.ocr_probe.return_value = False

        with self.assertRaises(ModelStartupError):
            self.initialize()

        self.factory.assert_not_called()

    def test_missing_manifest_refuses_startup(self):
        self.manifest_path.unlink()

        with self.assertRaises(ModelStartupError):
            self.initialize()

        self.factory.assert_not_called()

    def test_missing_snapshot_refuses_startup(self):
        self.weights.unlink()
        self.snapshot.rmdir()

        with self.assertRaises(ModelStartupError):
            self.initialize()

        self.factory.assert_not_called()

    def test_startup_failure_is_sanitized(self):
        self.ocr_probe.side_effect = RuntimeError(
            "synthetic-private-error"
        )

        with self.assertRaises(ModelStartupError) as error:
            self.initialize()

        self.assertNotIn(
            "synthetic-private-error",
            str(error.exception),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
