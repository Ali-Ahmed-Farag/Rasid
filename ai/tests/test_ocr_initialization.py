"""Test pinned OCR initialization and failure handling."""

import hashlib
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from rasid_ai.ocr_initialization import (
    OcrInitializationError,
    initialize_ocr_assets,
    verify_package_versions,
)


class OcrInitializationTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.base = Path(directory.name)
        self.root = self.base / "assets"
        self.source = self.base / "source"

        self.root.mkdir()
        self.source.mkdir()

        self.expected = {}

        for language in ("ara", "eng"):
            filename = f"{language}.traineddata"
            content = f"fictional-{language}".encode()

            (self.source / filename).write_bytes(content)

            self.expected[filename] = hashlib.sha256(
                content
            ).hexdigest()

        patcher = patch(
            "rasid_ai.ocr_initialization.OCR_CHECKSUMS",
            self.expected,
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def initialize(self):
        return initialize_ocr_assets(
            self.root, source=self.source
        )

    def test_valid_assets_are_published(self):
        result = self.initialize()

        self.assertEqual(result, self.root / "tessdata")
        self.assertEqual(
            set(path.name for path in result.iterdir()),
            set(self.expected),
        )

    def test_initialization_is_idempotent(self):
        first = self.initialize()
        second = self.initialize()

        self.assertEqual(first, second)

    def test_existing_assets_do_not_require_source(self):
        first = self.initialize()

        for path in self.source.iterdir():
            path.unlink()

        self.assertEqual(self.initialize(), first)

    def test_missing_source_asset_is_rejected(self):
        (self.source / "ara.traineddata").unlink()

        with self.assertRaises(OcrInitializationError):
            self.initialize()

        self.assertEqual(list(self.root.iterdir()), [])

    def test_modified_source_asset_is_rejected(self):
        (self.source / "eng.traineddata").write_bytes(
            b"corrupted"
        )

        with self.assertRaises(OcrInitializationError):
            self.initialize()

        self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_corruption_is_not_overwritten(self):
        result = self.initialize()
        target = result / "ara.traineddata"

        target.chmod(0o644)
        target.write_bytes(b"corrupted")

        with self.assertRaises(OcrInitializationError):
            self.initialize()

        self.assertEqual(target.read_bytes(), b"corrupted")

    def test_symbolic_source_is_rejected(self):
        target = self.source / "ara.traineddata"
        target.unlink()

        target.symlink_to(
            self.source / "eng.traineddata"
        )

        with self.assertRaises(OcrInitializationError):
            self.initialize()

        self.assertEqual(list(self.root.iterdir()), [])

    def test_invalid_root_is_rejected(self):
        with self.assertRaises(OcrInitializationError):
            initialize_ocr_assets(
                self.root / "missing",
                source=self.source,
            )

    def test_pinned_package_versions(self):
        with patch(
            "rasid_ai.ocr_initialization.subprocess.check_output",
            return_value="1:4.1.0-2",
        ) as query:
            verify_package_versions()

        self.assertEqual(query.call_count, 2)

    def test_unexpected_package_version_is_rejected(self):
        with patch(
            "rasid_ai.ocr_initialization.subprocess.check_output",
            return_value="9.9.9",
        ):
            with self.assertRaises(OcrInitializationError):
                verify_package_versions()


if __name__ == "__main__":
    unittest.main(verbosity=2)
