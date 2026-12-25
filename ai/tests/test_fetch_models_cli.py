"""Test model preparation CLI without network access."""

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import Mock

from rasid_ai.fetch_models_cli import main


class FetchModelsCliTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.base = Path(directory.name)
        self.root = self.base / "assets"
        self.root.mkdir()

        self.config = self.base / "embeddings.json"
        self.manifest = self.base / "manifest.json"

        self.revision = "a" * 40
        self.content = b"fictional-model"

        self.config.write_text(json.dumps({
            "modelId": "fictional/test-model",
            "modelSlug": "test-model",
            "vectorSize": 3,
            "version": self.revision,
        }))

        self.document = {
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
        }

        self.write_manifest()

        self.cached = self.base / "cached.bin"
        self.cached.write_bytes(self.content)

        self.client = Mock(return_value=str(self.cached))

    def write_manifest(self):
        self.manifest.write_text(json.dumps(self.document))

    def invoke(self, mode):
        with redirect_stdout(io.StringIO()):
            with redirect_stderr(io.StringIO()):
                return main([
                    "--config", str(self.config),
                    "--manifest", str(self.manifest),
                    "--root", str(self.root),
                    mode,
                ], download_file=self.client)

    def test_validation_only_does_not_download(self):
        self.assertEqual(self.invoke("--validate-only"), 0)
        self.client.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_download_publishes_verified_snapshot(self):
        self.assertEqual(self.invoke("--download"), 0)

        target = (
            self.root
            / f"test-model-{self.revision}"
            / "model.safetensors"
        )

        self.assertEqual(target.read_bytes(), self.content)
        self.client.assert_called_once()

    def test_invalid_revision_prevents_download(self):
        self.document["asset"]["revision"] = "main"
        self.write_manifest()

        self.assertEqual(self.invoke("--download"), 1)
        self.client.assert_not_called()

    def test_invalid_checksum_prevents_download(self):
        self.document["files"]["model.safetensors"] = "bad"
        self.write_manifest()

        self.assertEqual(self.invoke("--download"), 1)
        self.client.assert_not_called()

    def test_unsafe_filename_prevents_download(self):
        self.document["files"]["../outside"] = "a" * 64
        self.write_manifest()

        self.assertEqual(self.invoke("--download"), 1)
        self.client.assert_not_called()

    def test_duplicate_json_keys_are_rejected(self):
        self.manifest.write_text(
            '{"asset": {}, "asset": {}, "files": {}}'
        )

        self.assertEqual(self.invoke("--validate-only"), 1)
        self.client.assert_not_called()

    def test_missing_manifest_is_rejected(self):
        self.manifest.unlink()

        self.assertEqual(self.invoke("--download"), 1)
        self.client.assert_not_called()

    def test_checksum_failure_cleans_staging(self):
        self.cached.write_bytes(b"corrupted")

        self.assertEqual(self.invoke("--download"), 1)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_verified_snapshot_is_reused(self):
        self.assertEqual(self.invoke("--download"), 0)

        self.client.reset_mock()

        self.assertEqual(self.invoke("--download"), 0)
        self.client.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
