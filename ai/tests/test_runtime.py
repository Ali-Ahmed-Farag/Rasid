"""Verify offline runtime configuration and health behavior."""

import os
import unittest
from unittest.mock import patch
from uuid import UUID

from fastapi.testclient import TestClient

from rasid_ai.runtime import (
    RuntimeConfigurationError,
    create_runtime_app,
)


class RuntimeTests(unittest.TestCase):

    def make_app(self):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": "offline-integration",
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
        }, clear=True):
            return create_runtime_app()

    def test_missing_mode_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeConfigurationError):
                create_runtime_app()

    def test_production_mode_rejected(self):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": "production",
            "RASID_AI_SERVICE_KEY": "synthetic-test-key",
        }, clear=True):
            with self.assertRaises(RuntimeConfigurationError):
                create_runtime_app()

    def test_missing_service_key_rejected(self):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": "offline-integration",
        }, clear=True):
            with self.assertRaises(RuntimeConfigurationError):
                create_runtime_app()

    def test_blank_service_key_rejected(self):
        with patch.dict(os.environ, {
            "RASID_AI_RUNTIME_MODE": "offline-integration",
            "RASID_AI_SERVICE_KEY": "   ",
        }, clear=True):
            with self.assertRaises(RuntimeConfigurationError):
                create_runtime_app()

    def test_health_without_authentication(self):
        with TestClient(self.make_app()) as client:
            response = client.get("/v1/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "status": "degraded",
            "version": "0.1.0-offline-integration",
            "activeModel": "offline-integration",
        })

    def test_generated_request_id(self):
        with TestClient(self.make_app()) as client:
            response = client.get("/v1/health")

        UUID(response.headers["X-Request-Id"])

    def test_supplied_request_id_is_preserved(self):
        trace_id = "12345678-1234-4234-8234-123456789abc"

        with TestClient(self.make_app()) as client:
            response = client.get(
                "/v1/health",
                headers={"X-Request-Id": trace_id},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["X-Request-Id"], trace_id
        )

    def test_invalid_request_id_rejected(self):
        with TestClient(self.make_app()) as client:
            response = client.get(
                "/v1/health",
                headers={"X-Request-Id": "invalid-id"},
            )

        self.assertEqual(response.status_code, 400)

    def test_documentation_routes_disabled(self):
        with TestClient(self.make_app()) as client:
            for route in ("/docs", "/redoc", "/openapi.json"):
                with self.subTest(route=route):
                    self.assertEqual(
                        client.get(route).status_code, 404
                    )


if __name__ == "__main__":
    unittest.main(verbosity=2)
