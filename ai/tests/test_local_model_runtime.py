"""Verify local model integration lifecycle and startup failures."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from rasid_ai.runtime import create_offline_runtime_app
from rasid_ai.embeddings_config import EmbeddingsConfig
from rasid_ai.app import RuntimeState


class LocalModelRuntimeTests(unittest.TestCase):

    def environment(self, mode):
        return {
            "RASID_AI_RUNTIME_MODE": mode,
            "RASID_AI_SERVICE_KEY": "integration-test",
            "RASID_MODEL_CONFIG_PATH": "/config/embeddings.json",
            "RASID_MODEL_MANIFEST_PATH": "/manifests/model.json",
        }

    def config(self):
        return EmbeddingsConfig(
            model_id="BAAI/bge-m3",
            version="candidate",
            model_slug="bge-m3",
            vector_size=1024,
        )

    def test_local_model_modes(self):
        for mode in (
            "local-model-integration",
            "local-model-bilingual-draft",
        ):
            with self.subTest(mode=mode):
                models = SimpleNamespace(
                    runtime=RuntimeState(
                        actual_vector_size=1024,
                        embeddings_available=True,
                        ocr_available=True,
                    )
                )

                with patch.dict(
                    os.environ, self.environment(mode), clear=True
                ), patch(
                    "rasid_ai.embeddings_config.load_embeddings_config",
                    return_value=self.config(),
                ), patch(
                    "rasid_ai.model_startup.initialize_models",
                    return_value=models,
                ) as initialize:

                    app = create_offline_runtime_app()

                    with TestClient(app) as client:
                        response = client.get("/v1/health")
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual(
                            response.json()["activeModel"], "bge-m3"
                        )
                        self.assertEqual(
                            response.json()["status"], "degraded"
                        )
                        self.assertIs(
                            app.state.initialized_models, models
                        )
                        initialize.assert_called_once()

                    self.assertIsNone(app.state.initialized_models)
                    self.assertIsNone(app.state.embeddings_config)

    def test_failed_model_startup(self):
        with patch.dict(
            os.environ,
            self.environment("local-model-bilingual-draft"),
            clear=True,
        ), patch(
            "rasid_ai.embeddings_config.load_embeddings_config",
            return_value=self.config(),
        ), patch(
            "rasid_ai.model_startup.initialize_models",
            side_effect=RuntimeError("Model startup failed."),
        ):
            app = create_offline_runtime_app()

            with self.assertRaises(RuntimeError):
                with TestClient(app):
                    self.fail("Startup must fail.")

            self.assertIsNone(app.state.initialized_models)

    def test_vector_dimension_mismatch(self):
        models = SimpleNamespace(
            runtime=RuntimeState(actual_vector_size=768)
        )

        with patch.dict(
            os.environ,
            self.environment("local-model-bilingual-draft"),
            clear=True,
        ), patch(
            "rasid_ai.embeddings_config.load_embeddings_config",
            return_value=self.config(),
        ), patch(
            "rasid_ai.model_startup.initialize_models",
            return_value=models,
        ):
            app = create_offline_runtime_app()

            with self.assertRaises(Exception):
                with TestClient(app):
                    self.fail("Dimension mismatch must fail startup.")

            self.assertIsNone(app.state.initialized_models)
