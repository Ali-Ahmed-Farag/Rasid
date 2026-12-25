"""Verify asset integrity with fictional local files."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from rasid_ai.asset_integrity import (
    AssetIntegrityError,
    sha256_file,
    verify_asset_files,
)


class AssetIntegrityTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.base = Path(directory.name)
        self.root = self.base / "assets"
        self.root.mkdir()

        self.content = b"fictional-model-weights"
        self.file = self.root / "weights.bin"
        self.file.write_bytes(self.content)

        self.checksum = hashlib.sha256(
            self.content
        ).hexdigest()

        self.expected = {
            "weights.bin": self.checksum,
        }

    def test_valid_file(self):
        verify_asset_files(self.root, self.expected)
        self.assertEqual(
            sha256_file(self.file), self.checksum
        )

    def test_nested_file(self):
        nested = self.root / "tokenizer"
        nested.mkdir()
        (nested / "config.json").write_bytes(self.content)

        verify_asset_files(
            self.root,
            {"tokenizer/config.json": self.checksum},
        )

    def test_modified_file_rejected(self):
        self.file.write_bytes(b"modified")

        with self.assertRaises(AssetIntegrityError):
            verify_asset_files(self.root, self.expected)

    def test_missing_file_rejected(self):
        self.file.unlink()

        with self.assertRaises(AssetIntegrityError):
            verify_asset_files(self.root, self.expected)

    def test_empty_metadata_rejected(self):
        with self.assertRaises(AssetIntegrityError):
            verify_asset_files(self.root, {})

    def test_invalid_checksums_rejected(self):
        for checksum in ("", "abc", None, "G" * 64):
            with self.subTest(checksum=checksum):
                with self.assertRaises(AssetIntegrityError):
                    verify_asset_files(
                        self.root,
                        {"weights.bin": checksum},
                    )

    def test_unsafe_paths_rejected(self):
        for name in (
            "../weights.bin",
            "/weights.bin",
            "nested/../../weights.bin",
            "nested\\weights.bin",
            "./weights.bin",
            "nested//weights.bin",
            "weights.bin\x00",
        ):
            with self.subTest(name=name):
                with self.assertRaises(AssetIntegrityError):
                    verify_asset_files(
                        self.root,
                        {name: self.checksum},
                    )

    def test_symbolic_link_rejected(self):
        outside = self.base / "outside.bin"
        outside.write_bytes(self.content)

        link = self.root / "linked.bin"
        link.symlink_to(outside)

        with self.assertRaises(AssetIntegrityError):
            verify_asset_files(
                self.root,
                {"linked.bin": self.checksum},
            )

    def test_symbolic_parent_rejected(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "weights.bin").write_bytes(self.content)

        (self.root / "linked").symlink_to(
            outside, target_is_directory=True
        )

        with self.assertRaises(AssetIntegrityError):
            verify_asset_files(
                self.root,
                {"linked/weights.bin": self.checksum},
            )

    def test_symbolic_root_rejected(self):
        link = self.base / "linked-root"
        link.symlink_to(
            self.root, target_is_directory=True
        )

        with self.assertRaises(AssetIntegrityError):
            verify_asset_files(link, self.expected)

    def test_directory_is_not_a_file(self):
        (self.root / "directory").mkdir()

        with self.assertRaises(AssetIntegrityError):
            verify_asset_files(
                self.root,
                {"directory": self.checksum},
            )

    def test_verification_preserves_file(self):
        verify_asset_files(self.root, self.expected)

        self.assertEqual(
            self.file.read_bytes(), self.content
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
