"""Test application startup and health using fictional runtime dependencies."""

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.embeddings_config import EmbeddingsConfigError


class AppTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "embeddings.json"
        self.path.write_text(
            json.dumps({"modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional-test-model", "vectorSize": 3}),
            encoding="utf-8",
        )

    def make_app(self, runtime):
        return create_app(
            self.path,
            lambda config: runtime,
            version="test-version",
        )

    def test_health_without_authentication(self):
        runtime = RuntimeState(3, True, True, True, True)
        with TestClient(self.make_app(runtime)) as client:
            response = client.get("/v1/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "status": "ok",
            "version": "test-version",
            "activeModel": "fictional-test-model",
        })

    def test_unavailable_dependencies_report_degraded(self):
        for dependency in (
            "embeddings_available",
            "qdrant_available",
            "provider_available",
            "ocr_available",
        ):
            with self.subTest(dependency=dependency):
                runtime = RuntimeState(3, True, True, True, True)
                setattr(runtime, dependency, False)
                with TestClient(self.make_app(runtime)) as client:
                    response = client.get("/v1/health")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["status"], "degraded")

    def test_dimension_mismatch_refuses_startup(self):
        with self.assertRaises(EmbeddingsConfigError):
            with TestClient(self.make_app(RuntimeState(4))):
                self.fail("Startup should reject mismatched dimensions.")

    def test_missing_configuration_refuses_startup(self):
        self.path.unlink()
        with self.assertRaises(EmbeddingsConfigError):
            with TestClient(self.make_app(RuntimeState(3))):
                self.fail("Startup should reject missing configuration.")

    def test_health_reflects_last_known_dependency_state(self):
        runtime = RuntimeState(3)
        with TestClient(self.make_app(runtime)) as client:
            self.assertEqual(client.get("/v1/health").json()["status"], "degraded")
            runtime.embeddings_available = True
            runtime.qdrant_available = True
            runtime.provider_available = True
            runtime.ocr_available = True
            self.assertEqual(client.get("/v1/health").json()["status"], "ok")

    def test_runtime_documentation_routes_are_disabled(self):
        with TestClient(self.make_app(RuntimeState(3))) as client:
            for route in ("/docs", "/redoc", "/openapi.json"):
                with self.subTest(route=route):
                    self.assertEqual(client.get(route).status_code, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
