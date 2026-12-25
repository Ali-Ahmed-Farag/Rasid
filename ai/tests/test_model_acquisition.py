"""Test model acquisition without network access."""

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from rasid_ai.embeddings_config import EmbeddingsConfig
from rasid_ai.model_assets import validate_model_asset
from rasid_ai.model_acquisition import (
    ModelAcquisitionError,
    acquire_model,
)


class ModelAcquisitionTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)
        self.revision = "a" * 40
        self.content = b"fictional-model-weights"

        config = EmbeddingsConfig(
            model_id="fictional/test-model",
            model_slug="test-model",
            version=self.revision,
            vector_size=3,
        )

        self.asset = validate_model_asset({
            "modelId": config.model_id,
            "modelSlug": config.model_slug,
            "revision": config.version,
            "license": "MIT",
        }, config)

        self.expected = {
            "weights.bin": hashlib.sha256(
                self.content
            ).hexdigest(),
        }

    def download(self, asset, destination):
        self.assertEqual(asset, self.asset)
        (destination / "weights.bin").write_bytes(
            self.content
        )

    def acquire(self, downloader):
        return acquire_model(
            self.asset,
            root=self.root,
            expected=self.expected,
            downloader=downloader,
        )

    def test_valid_snapshot_is_published(self):
        result = self.acquire(self.download)

        self.assertEqual(
            result.name,
            f"test-model-{self.revision}",
        )

        self.assertEqual(
            (result / "weights.bin").read_bytes(),
            self.content,
        )

        self.assertEqual(list(self.root.iterdir()), [result])

    def test_verified_snapshot_is_reused(self):
        first = self.acquire(self.download)
        downloader = Mock()

        second = self.acquire(downloader)

        self.assertEqual(first, second)
        downloader.assert_not_called()

    def test_corrupt_snapshot_is_not_published(self):
        def download(asset, destination):
            (destination / "weights.bin").write_bytes(
                b"corrupted"
            )

        with self.assertRaises(ModelAcquisitionError):
            self.acquire(download)

        self.assertEqual(list(self.root.iterdir()), [])

    def test_missing_file_is_not_published(self):
        with self.assertRaises(ModelAcquisitionError):
            self.acquire(lambda asset, destination: None)

        self.assertEqual(list(self.root.iterdir()), [])

    def test_download_failure_cleans_staging(self):
        def download(asset, destination):
            self.download(asset, destination)
            raise RuntimeError("synthetic-private-error")

        with self.assertRaises(ModelAcquisitionError) as error:
            self.acquire(download)

        self.assertNotIn(
            "synthetic-private-error", str(error.exception)
        )

        self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_corrupt_snapshot_is_not_overwritten(self):
        result = self.acquire(self.download)
        target = result / "weights.bin"
        target.write_bytes(b"corrupted")

        downloader = Mock()

        with self.assertRaises(ModelAcquisitionError):
            self.acquire(downloader)

        downloader.assert_not_called()
        self.assertEqual(target.read_bytes(), b"corrupted")

    def test_extra_file_is_rejected(self):
        def download(asset, destination):
            self.download(asset, destination)
            (destination / "unexpected.py").write_text(
                "fictional"
            )

        with self.assertRaises(ModelAcquisitionError):
            self.acquire(download)

        self.assertEqual(list(self.root.iterdir()), [])

    def test_symbolic_link_is_rejected(self):
        def download(asset, destination):
            self.download(asset, destination)
            (destination / "linked.bin").symlink_to(
                destination / "weights.bin"
            )

        with self.assertRaises(ModelAcquisitionError):
            self.acquire(download)

        self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_extra_file_is_rejected(self):
        result = self.acquire(self.download)
        (result / "extra.bin").write_bytes(b"extra")

        downloader = Mock()

        with self.assertRaises(ModelAcquisitionError):
            self.acquire(downloader)

        downloader.assert_not_called()

    def test_invalid_storage_directory_is_rejected(self):
        downloader = Mock()

        with self.assertRaises(ModelAcquisitionError):
            acquire_model(
                self.asset,
                root=self.root / "missing",
                expected=self.expected,
                downloader=downloader,
            )

        downloader.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
