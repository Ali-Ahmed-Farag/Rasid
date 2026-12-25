"""Test multilingual embedding input security boundaries."""

import unittest
from unittest.mock import Mock

from rasid_ai.embedding_input import (
    MAX_INPUT_CHARACTERS,
    validate_embedding_input,
)
from rasid_ai.embedding_loader import (
    EmbeddingLoadError,
    LoadedEmbedding,
)


class EmbeddingInputTests(unittest.TestCase):

    def test_multilingual_input(self):
        for text in (
            "This is an English sentence.",
            "هذا نص باللغة العربية.",
            "الجو النهارده حلو أوي.",
            "اختبار Arabic and English.",
            "Valid Unicode 😀",
        ):
            with self.subTest(text=text):
                validate_embedding_input(text)

    def test_exact_character_boundary(self):
        for char in ("a", "ع", "😀"):
            validate_embedding_input(
                char * MAX_INPUT_CHARACTERS
            )

    def test_oversized_input(self):
        for char in ("a", "ع", "😀"):
            with self.assertRaises(ValueError):
                validate_embedding_input(
                    char * (MAX_INPUT_CHARACTERS + 1)
                )

    def test_invalid_input(self):
        for value in ("", "   ", None, 123, b"text", "\ud800"):
            with self.assertRaises(ValueError):
                validate_embedding_input(value)

    def test_oversized_input_never_reaches_encoder(self):
        encoder = Mock()
        loaded = LoadedEmbedding("bge-m3", 1024, encoder)

        with self.assertRaises(EmbeddingLoadError):
            loaded.encode("ع" * (MAX_INPUT_CHARACTERS + 1))

        encoder.assert_not_called()

    def test_valid_input_reaches_encoder_unchanged(self):
        encoder = Mock(return_value=[1.0] * 1024)
        loaded = LoadedEmbedding("bge-m3", 1024, encoder)
        text = "الجو النهارده sunny."

        self.assertEqual(len(loaded.encode(text)), 1024)
        encoder.assert_called_once_with(text)
