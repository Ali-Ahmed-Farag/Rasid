"""Test pinned download behavior without external network access."""

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

from rasid_ai.model_assets import ModelAsset
from rasid_ai.model_download import (
    ModelDownloadError,
    download_pinned_files,
)


class ModelDownloadTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)
        self.destination = self.root / "staging"
        self.destination.mkdir()

        self.cached = self.root / "cached.bin"
        self.cached.write_bytes(b"fictional-asset")

        self.asset = ModelAsset(
            model_id="fictional/test-model",
            model_slug="test-model",
            revision="a" * 40,
            license_id="MIT",
        )

        self.client = Mock(return_value=str(self.cached))

    def download(self, filenames=("model.safetensors",)):
        download_pinned_files(
            self.asset,
            self.destination,
            filenames=filenames,
            download_file=self.client,
        )

    def test_exact_pinned_download_arguments(self):
        self.download()

        self.client.assert_called_once_with(
            repo_id=self.asset.model_id,
            revision=self.asset.revision,
            filename="model.safetensors",
            repo_type="model",
            token=False,
            local_files_only=False,
            endpoint="https://huggingface.co",
        )

    def test_downloaded_file_is_materialized(self):
        self.download()

        target = self.destination / "model.safetensors"

        self.assertEqual(
            target.read_bytes(), b"fictional-asset"
        )
        self.assertFalse(target.is_symlink())

    def test_nested_files(self):
        self.download(("tokenizer/config.json",))

        target = self.destination / "tokenizer/config.json"
        self.assertEqual(
            target.read_bytes(), b"fictional-asset"
        )

    def test_only_declared_files_are_requested(self):
        self.download(("config.json", "model.safetensors"))

        names = [
            call.kwargs["filename"]
            for call in self.client.call_args_list
        ]

        self.assertEqual(
            names, ["config.json", "model.safetensors"]
        )

    def test_empty_file_list_is_rejected(self):
        with self.assertRaises(ModelDownloadError):
            self.download(())

        self.client.assert_not_called()

    def test_duplicate_files_are_rejected(self):
        with self.assertRaises(ModelDownloadError):
            self.download(("config.json", "config.json"))

        self.client.assert_not_called()

    def test_unsafe_paths_rejected_before_download(self):
        for name in (
            "../outside",
            "/absolute",
            "nested/../../outside",
            "nested\\outside",
            "./config.json",
            "nested//config.json",
        ):
            with self.subTest(name=name):
                with self.assertRaises(ModelDownloadError):
                    self.download(("config.json", name))

        self.client.assert_not_called()

    def test_unpinned_revision_rejected(self):
        self.asset = replace(self.asset, revision="main")

        with self.assertRaises(ModelDownloadError):
            self.download()

        self.client.assert_not_called()

    def test_invalid_model_identity_rejected(self):
        self.asset = replace(
            self.asset, model_id="../outside"
        )

        with self.assertRaises(ModelDownloadError):
            self.download()

        self.client.assert_not_called()

    def test_nonempty_destination_rejected(self):
        (self.destination / "existing").write_bytes(b"data")

        with self.assertRaises(ModelDownloadError):
            self.download()

        self.client.assert_not_called()

    def test_missing_downloaded_file_rejected(self):
        self.client.return_value = str(
            self.root / "missing.bin"
        )

        with self.assertRaises(ModelDownloadError):
            self.download()

    def test_provider_error_is_sanitized(self):
        self.client.side_effect = RuntimeError(
            "synthetic-private-error"
        )

        with self.assertRaises(ModelDownloadError) as error:
            self.download()

        self.assertNotIn(
            "synthetic-private-error",
            str(error.exception),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
