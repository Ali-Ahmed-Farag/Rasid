"""Verify that message prompt loading enforces the registered artifact."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from rasid_ai.errors import ServiceError
from rasid_ai.message_prompt import load_message_prompt


class RegisteredMessagePromptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "message-analyzer" / "v2.txt"
        self.path.parent.mkdir()
        self.text = "Fictional registered instructions.\n"
        self.path.write_bytes(self.text.encode("utf-8"))
        self.registry = {
            "format_version": 1,
            "prompts": [{
                "version": "message-analyzer-v2",
                "path": "message-analyzer/v2.txt",
                "sha256": hashlib.sha256(
                    self.text.encode("utf-8")
                ).hexdigest(),
            }],
        }
        self.save_registry()

    def save_registry(self):
        (self.root / "registry.json").write_text(
            json.dumps(self.registry), encoding="utf-8"
        )

    def assert_rejected(self, path=None):
        with self.assertRaises(ServiceError) as caught:
            load_message_prompt(self.path if path is None else path)
        self.assertEqual(caught.exception.code, "internal_error")
        self.assertIsNone(caught.exception.__context__)
        self.assertNotIn(self.text.strip(), str(caught.exception))

    def test_registered_text_loads_with_normalized_line_endings(self):
        self.path.write_bytes(
            self.text.replace("\n", "\r\n").encode("utf-8")
        )
        self.assertEqual(load_message_prompt(self.path), self.text)

    def test_missing_registry_prevents_loading(self):
        (self.root / "registry.json").unlink()
        self.assert_rejected()

    def test_changed_prompt_prevents_loading(self):
        self.path.write_text(
            "Fictional modified prompt.", encoding="utf-8"
        )
        self.assert_rejected()

    def test_wrong_registered_version_prevents_loading(self):
        self.registry["prompts"][0]["version"] = "message-analyzer-v3"
        self.save_registry()
        self.assert_rejected()

    def test_extra_prompt_prevents_loading(self):
        (self.root / "extra.txt").write_text(
            "Fictional extra.", encoding="utf-8"
        )
        self.assert_rejected()

    def test_different_registered_file_is_not_the_message_prompt(self):
        other = self.path.parent / "other.txt"
        other.write_bytes(self.path.read_bytes())
        self.registry["prompts"].append({
            **self.registry["prompts"][0],
            "version": "other-v2",
            "path": "message-analyzer/other.txt",
        })
        self.save_registry()
        self.assert_rejected(other)
        self.assertEqual(load_message_prompt(self.path), self.text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
