"""Regression tests for local asset security controls."""

import hashlib
import os
import tempfile
import unittest
from pathlib import Path

from rasid_ai.asset_integrity import (
    AssetIntegrityError,
    verify_asset_files,
)
from rasid_ai.fetch_models_cli import load_manifest


class AssetSecurityHardeningTests(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.payload = b"synthetic model asset"
        self.expected = {
            "model.bin": hashlib.sha256(self.payload).hexdigest()
        }

    def test_parent_symlink_rejected(self):
        real = self.root / "real"
        snapshot = real / "snapshot"
        snapshot.mkdir(parents=True)
        (snapshot / "model.bin").write_bytes(self.payload)
        alias = self.root / "alias"
        alias.symlink_to(real, target_is_directory=True)

        with self.assertRaises(AssetIntegrityError):
            verify_asset_files(alias / "snapshot", self.expected)

    def test_hardlinked_asset_rejected(self):
        original = self.root / "original.bin"
        original.write_bytes(self.payload)
        snapshot = self.root / "snapshot"
        snapshot.mkdir()
        os.link(original, snapshot / "model.bin")

        with self.assertRaises(AssetIntegrityError):
            verify_asset_files(snapshot, self.expected)

    def test_regular_asset_accepted(self):
        (self.root / "model.bin").write_bytes(self.payload)
        verify_asset_files(self.root, self.expected)

    def test_oversized_manifest_rejected(self):
        manifest = self.root / "manifest.json"
        manifest.write_bytes(b" " * (1024 * 1024 + 1))

        with self.assertRaisesRegex(ValueError, "size limit"):
            load_manifest(manifest, None)

    def test_symlink_manifest_rejected(self):
        original = self.root / "original.json"
        original.write_text("{}")
        manifest = self.root / "manifest.json"
        manifest.symlink_to(original)

        with self.assertRaisesRegex(ValueError, "Invalid asset manifest"):
            load_manifest(manifest, None)

    def test_manifest_parent_symlink_rejected(self):
        real = self.root / "real"
        real.mkdir()
        (real / "manifest.json").write_text("{}")
        alias = self.root / "alias"
        alias.symlink_to(real, target_is_directory=True)

        with self.assertRaises(AssetIntegrityError):
            load_manifest(alias / "manifest.json", None)
