"""Test bilingual OCR asset validation with synthetic files."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from rasid_ai.ocr_assets import (
    OCR_LANGUAGES,
    OCR_REQUIRED_FILES,
    OcrAssetError,
    verify_ocr_assets,
)


class OcrAssetTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.root = Path(directory.name)
        self.expected = {}

        for language in OCR_LANGUAGES:
            filename = f"{language}.traineddata"
            content = f"fictional-{language}".encode()

            (self.root / filename).write_bytes(content)

            self.expected[filename] = hashlib.sha256(
                content
            ).hexdigest()

    def test_required_languages(self):
        self.assertEqual(
            OCR_REQUIRED_FILES,
            {"ara.traineddata", "eng.traineddata"},
        )

    def test_both_language_assets_are_verified(self):
        result = verify_ocr_assets(
            self.root, self.expected
        )

        self.assertEqual(result, self.root.resolve())

    def test_missing_arabic_asset_is_rejected(self):
        (self.root / "ara.traineddata").unlink()

        with self.assertRaises(OcrAssetError):
            verify_ocr_assets(self.root, self.expected)

    def test_missing_english_asset_is_rejected(self):
        (self.root / "eng.traineddata").unlink()

        with self.assertRaises(OcrAssetError):
            verify_ocr_assets(self.root, self.expected)

    def test_incomplete_manifest_is_rejected(self):
        for filename in OCR_REQUIRED_FILES:
            with self.subTest(filename=filename):
                expected = dict(self.expected)
                del expected[filename]

                with self.assertRaises(OcrAssetError):
                    verify_ocr_assets(self.root, expected)

    def test_modified_language_asset_is_rejected(self):
        (self.root / "ara.traineddata").write_bytes(
            b"modified"
        )

        with self.assertRaises(OcrAssetError):
            verify_ocr_assets(self.root, self.expected)

    def test_empty_asset_is_rejected(self):
        filename = "eng.traineddata"

        (self.root / filename).write_bytes(b"")

        self.expected[filename] = hashlib.sha256(
            b""
        ).hexdigest()

        with self.assertRaises(OcrAssetError):
            verify_ocr_assets(self.root, self.expected)

    def test_extra_language_file_is_rejected(self):
        (self.root / "extra.traineddata").write_bytes(
            b"fictional"
        )

        with self.assertRaises(OcrAssetError):
            verify_ocr_assets(self.root, self.expected)

    def test_symbolic_language_file_is_rejected(self):
        target = self.root / "ara.traineddata"
        target.unlink()

        target.symlink_to(
            self.root / "eng.traineddata"
        )

        with self.assertRaises(OcrAssetError):
            verify_ocr_assets(self.root, self.expected)

    def test_invalid_checksum_is_rejected(self):
        self.expected["ara.traineddata"] = "invalid"

        with self.assertRaises(OcrAssetError):
            verify_ocr_assets(self.root, self.expected)

    def test_verification_does_not_modify_assets(self):
        before = {
            path.name: path.read_bytes()
            for path in self.root.iterdir()
        }

        verify_ocr_assets(self.root, self.expected)

        after = {
            path.name: path.read_bytes()
            for path in self.root.iterdir()
        }

        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main(verbosity=2)
