"""Verify unified embedding and OCR initialization."""

import hashlib
import io
import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import Mock, patch

from rasid_ai.fetch_models_cli import main


class UnifiedModelCliTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.base = Path(directory.name)
        self.root = self.base / "models"
        self.root.mkdir()

        self.config = self.base / "embeddings.json"
        self.manifest = self.base / "manifest.json"
        self.cached = self.base / "cached"

        self.revision = "a" * 40
        self.content = b"synthetic-model"

        self.cached.write_bytes(self.content)

        self.config.write_text(json.dumps({
            "modelId": "fictional/test-model",
            "modelSlug": "test-model",
            "version": self.revision,
            "vectorSize": 3,
        }))

        self.manifest.write_text(json.dumps({
            "asset": {
                "modelId": "fictional/test-model",
                "modelSlug": "test-model",
                "revision": self.revision,
                "license": "MIT",
            },
            "files": {
                "model.safetensors": hashlib.sha256(
                    self.content
                ).hexdigest()
            },
        }))

        self.client = Mock(
            return_value=str(self.cached)
        )

        self.snapshot = (
            self.root / f"test-model-{self.revision}"
        )

    def invoke(self, *arguments):
        with redirect_stdout(io.StringIO()):
            with redirect_stderr(io.StringIO()):
                return main([
                    "--config", str(self.config),
                    "--manifest", str(self.manifest),
                    "--root", str(self.root),
                    *arguments,
                ], download_file=self.client)

    def test_verify_existing_snapshot(self):
        self.assertEqual(self.invoke("--download"), 0)
        self.client.reset_mock()

        self.assertEqual(self.invoke("--verify-only"), 0)
        self.client.assert_not_called()

    def test_verify_missing_snapshot(self):
        self.assertEqual(self.invoke("--verify-only"), 1)
        self.client.assert_not_called()

    def test_verify_corrupted_snapshot(self):
        self.assertEqual(self.invoke("--download"), 0)

        target = self.snapshot / "model.safetensors"
        target.write_bytes(b"corrupted")

        self.client.reset_mock()

        self.assertEqual(self.invoke("--verify-only"), 1)
        self.client.assert_not_called()

    def test_unified_initialization(self):
        with patch(
            "rasid_ai.fetch_models_cli.verify_package_versions"
        ) as packages:
            with patch(
                "rasid_ai.fetch_models_cli.initialize_ocr_assets"
            ) as ocr:

                self.assertEqual(
                    self.invoke(
                        "--download", "--include-ocr"
                    ),
                    0,
                )

                packages.assert_called_once()
                ocr.assert_called_once_with(
                    self.root / "ocr"
                )

    def test_ocr_package_failure_prevents_download(self):
        with patch(
            "rasid_ai.fetch_models_cli.verify_package_versions",
            side_effect=RuntimeError,
        ):
            self.assertEqual(
                self.invoke(
                    "--download", "--include-ocr"
                ),
                1,
            )

        self.client.assert_not_called()

    def test_verify_both_asset_types(self):
        self.assertEqual(self.invoke("--download"), 0)
        self.client.reset_mock()

        with patch(
            "rasid_ai.ocr_assets.verify_ocr_assets"
        ) as verify:

            self.assertEqual(
                self.invoke(
                    "--verify-only", "--include-ocr"
                ),
                0,
            )

            verify.assert_called_once()

        self.client.assert_not_called()

    def test_verify_missing_ocr_assets(self):
        self.assertEqual(self.invoke("--download"), 0)
        self.client.reset_mock()

        self.assertEqual(
            self.invoke(
                "--verify-only", "--include-ocr"
            ),
            1,
        )

        self.client.assert_not_called()

    def test_metadata_mode_rejects_ocr_flag(self):
        self.assertEqual(
            self.invoke(
                "--validate-only", "--include-ocr"
            ),
            1,
        )

        self.client.assert_not_called()


if __name__ == "__main__":
    unittest.main()
