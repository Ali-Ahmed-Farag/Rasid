"""Verify model retention and startup failure behavior."""

import json
import tempfile
import unittest

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from fastapi.testclient import TestClient

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.embeddings_config import EmbeddingsConfigError


class ModelLifecycleTests(unittest.TestCase):

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)

        self.config = Path(temporary.name) / "embeddings.json"

        self.config.write_text(json.dumps({
            "modelId": "BAAI/bge-m3",
            "version": "5617a9f61b028005a4858fdac845db406aefb181",
            "modelSlug": "bge-m3",
            "vectorSize": 1024,
        }))

        self.models = SimpleNamespace(
            embedding=Mock(),
            runtime=RuntimeState(
                actual_vector_size=1024,
                embeddings_available=True,
                ocr_available=True,
            ),
        )

        self.loader = Mock(return_value=self.models)
        self.legacy_loader = Mock()

    def create_application(self):
        return create_app(
            config_path=self.config,
            runtime_loader=self.legacy_loader,
            initialized_models_loader=self.loader,
            version="0.1.0-model-candidate",
        )

    def test_models_retained_during_lifespan(self):
        app = self.create_application()

        with TestClient(app):
            self.assertIs(
                app.state.initialized_models,
                self.models,
            )

    def test_models_initialized_once(self):
        app = self.create_application()

        with TestClient(app) as client:
            for _ in range(3):
                response = client.get("/v1/health")
                self.assertEqual(response.status_code, 200)

            self.loader.assert_called_once()
            self.legacy_loader.assert_not_called()

    def test_health_reports_actual_model(self):
        app = self.create_application()

        with TestClient(app) as client:
            response = client.get("/v1/health")

            self.assertEqual(response.status_code, 200)

            self.assertEqual(response.json(), {
                "status": "degraded",
                "version": "0.1.0-model-candidate",
                "activeModel": "bge-m3",
            })

    def test_models_released_after_shutdown(self):
        app = self.create_application()

        with TestClient(app):
            self.assertIsNotNone(
                app.state.initialized_models
            )

        self.assertIsNone(app.state.initialized_models)
        self.assertIsNone(app.state.runtime)

    def test_dimension_mismatch_rejects_startup(self):
        self.models.runtime.actual_vector_size = 768

        app = self.create_application()

        with self.assertRaises(EmbeddingsConfigError):
            with TestClient(app):
                self.fail("Startup should fail.")

    def test_loader_failure_rejects_startup(self):
        self.loader.side_effect = RuntimeError(
            "Model initialization failed."
        )

        app = self.create_application()

        with self.assertRaises(RuntimeError):
            with TestClient(app):
                self.fail("Startup should fail.")


if __name__ == "__main__":
    unittest.main()
