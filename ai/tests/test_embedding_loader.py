"""Verify offline embedding initialization with synthetic encoders."""

import hashlib
import tempfile
import unittest

from pathlib import Path
from dataclasses import replace
from unittest.mock import Mock

from rasid_ai.embeddings_config import EmbeddingsConfig
from rasid_ai.model_assets import ModelAsset
from rasid_ai.embedding_loader import (
    EmbeddingLoadError,
    PROBE_TEXTS,
    load_offline_embedding,
)


class EmbeddingLoaderTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)

        content = b"fictional-model"

        (self.root / "model.safetensors").write_bytes(
            content
        )

        self.expected = {
            "model.safetensors": hashlib.sha256(
                content
            ).hexdigest()
        }

        self.config = EmbeddingsConfig(
            model_id="fictional/test-model",
            model_slug="test-model",
            version="a" * 40,
            vector_size=3,
        )

        self.asset = ModelAsset(
            model_id=self.config.model_id,
            model_slug=self.config.model_slug,
            revision=self.config.version,
            license_id="MIT",
        )

        self.encoder = Mock(
            return_value=[0.1, 0.2, 0.3]
        )

        self.factory = Mock(
            return_value=self.encoder
        )

    def load(self):
        return load_offline_embedding(
            self.config,
            self.asset,
            root=self.root,
            expected=self.expected,
            factory=self.factory,
        )

    def test_verified_model_is_loaded(self):
        loaded = self.load()

        self.assertEqual(
            loaded.model_slug, "test-model"
        )
        self.assertEqual(loaded.vector_size, 3)

    def test_offline_factory_arguments(self):
        self.load()

        self.factory.assert_called_once_with(
            model_path=self.root.resolve(),
            local_files_only=True,
            trust_remote_code=False,
            device="cpu",
        )

    def test_all_language_probes_are_executed(self):
        self.load()

        actual = tuple(
            call.args[0]
            for call in self.encoder.call_args_list
        )

        self.assertEqual(actual, PROBE_TEXTS)

    def test_arabic_english_and_mixed_input(self):
        loaded = self.load()

        for text in (
            "رسالة عربية",
            "English message",
            "رسالة mixed language",
        ):
            with self.subTest(text=text):
                self.assertEqual(
                    loaded.encode(text),
                    (0.1, 0.2, 0.3),
                )

    def test_dimension_mismatch_rejects_startup(self):
        self.encoder.return_value = [0.1, 0.2]

        with self.assertRaises(EmbeddingLoadError):
            self.load()

    def test_later_language_probe_failure_rejects_startup(self):
        self.encoder.side_effect = [
            [0.1, 0.2, 0.3],
            [0.1, 0.2],
        ]

        with self.assertRaises(EmbeddingLoadError):
            self.load()

    def test_invalid_vectors_reject_startup(self):
        for vector in (
            [float("nan"), 0.2, 0.3],
            [float("inf"), 0.2, 0.3],
            [True, 0.2, 0.3],
            ["0.1", 0.2, 0.3],
            [0.0, 0.0, 0.0],
            None,
            [[0.1, 0.2, 0.3]],
        ):
            with self.subTest(vector=vector):
                self.encoder.return_value = vector

                with self.assertRaises(EmbeddingLoadError):
                    self.load()

    def test_corrupted_assets_prevent_model_loading(self):
        (self.root / "model.safetensors").write_bytes(
            b"corrupted"
        )

        with self.assertRaises(EmbeddingLoadError):
            self.load()

        self.factory.assert_not_called()

    def test_extra_assets_prevent_model_loading(self):
        (self.root / "unexpected.py").write_text(
            "fictional"
        )

        with self.assertRaises(EmbeddingLoadError):
            self.load()

        self.factory.assert_not_called()

    def test_identity_mismatch_prevents_model_loading(self):
        self.asset = replace(
            self.asset, revision="b" * 40
        )

        with self.assertRaises(EmbeddingLoadError):
            self.load()

        self.factory.assert_not_called()

    def test_factory_failure_is_sanitized(self):
        self.factory.side_effect = RuntimeError(
            "synthetic-private-error"
        )

        with self.assertRaises(EmbeddingLoadError) as error:
            self.load()

        self.assertNotIn(
            "synthetic-private-error",
            str(error.exception),
        )

    def test_invalid_encoder_is_rejected(self):
        self.factory.return_value = None

        with self.assertRaises(EmbeddingLoadError):
            self.load()

    def test_runtime_dimension_mismatch_is_rejected(self):
        loaded = self.load()

        self.encoder.return_value = [0.1]

        with self.assertRaises(EmbeddingLoadError):
            loaded.encode("synthetic text")

    def test_invalid_input_does_not_call_encoder(self):
        loaded = self.load()
        self.encoder.reset_mock()

        for value in ("", "   ", None, 123, "\ud800"):
            with self.subTest(value=value):
                with self.assertRaises(EmbeddingLoadError):
                    loaded.encode(value)

        self.encoder.assert_not_called()

    def test_runtime_error_does_not_expose_input(self):
        loaded = self.load()

        self.encoder.side_effect = RuntimeError(
            "synthetic-private-input"
        )

        with self.assertRaises(EmbeddingLoadError) as error:
            loaded.encode("synthetic-private-input")

        self.assertNotIn(
            "synthetic-private-input",
            str(error.exception),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
