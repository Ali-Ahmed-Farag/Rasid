"""Verify exclusive initialization locking and cleanup."""

import tempfile
import unittest
from pathlib import Path

from rasid_ai.asset_lock import exclusive_asset_lock


class AssetLockTests(unittest.TestCase):

    def test_second_writer_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with exclusive_asset_lock(root):
                with self.assertRaises(BlockingIOError):
                    with exclusive_asset_lock(root):
                        self.fail("Concurrent writer admitted")

    def test_lock_released_after_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(RuntimeError):
                with exclusive_asset_lock(root):
                    raise RuntimeError("Synthetic failure")

            with exclusive_asset_lock(root):
                pass

    def test_lock_creates_no_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with exclusive_asset_lock(root):
                self.assertEqual(list(root.iterdir()), [])
