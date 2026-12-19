"""Check prompt inventory, stable text hashes and deliberate drift."""

import ast
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from rasid_ai.prompt_registry import PromptRegistryError, verify_prompt_registry

ROOT = Path(__file__).resolve().parents[1]


class PromptRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.prompt = self.root / "v1.txt"
        self.prompt.write_bytes(b"Fictional instructions.\n")
        self.record = {
            "version": "fixture-v1",
            "path": "v1.txt",
            "sha256": hashlib.sha256(self.prompt.read_bytes()).hexdigest(),
        }

    def write_registry(self, entries=None):
        data = {
            "format_version": 1,
            "prompts": entries if entries is not None else [self.record],
        }
        (self.root / "registry.json").write_text(
            json.dumps(data), encoding="utf-8"
        )

    def test_repository_prompt_matches_declared_version(self):
        tree = ast.parse(
            (ROOT / "rasid_ai/message_prompt.py").read_text(encoding="utf-8")
        )
        version = next(
            ast.literal_eval(node.value)
            for node in tree.body
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "PROMPT_VERSION"
                for target in node.targets
            )
        )
        prompts = verify_prompt_registry(ROOT / "prompts")
        self.assertIn(version, prompts)
        self.assertEqual(
            prompts[version],
            (ROOT / "prompts/message-analyzer/v1.txt").read_text(
                encoding="utf-8"
            ),
        )

    def test_lf_and_crlf_have_same_text_hash(self):
        self.write_registry()
        expected = verify_prompt_registry(self.root)
        self.prompt.write_bytes(b"Fictional instructions.\r\n")
        self.assertEqual(verify_prompt_registry(self.root), expected)

    def test_content_change_or_missing_final_newline_is_rejected(self):
        self.write_registry()
        for value in (
            b"Changed instructions.\n",
            b"Fictional instructions.",
        ):
            with self.subTest(value=value):
                self.prompt.write_bytes(value)
                with self.assertRaises(PromptRegistryError):
                    verify_prompt_registry(self.root)

    def test_unregistered_prompt_is_rejected(self):
        self.write_registry()
        (self.root / "extra.txt").write_bytes(b"Fictional extra prompt.\n")
        with self.assertRaises(PromptRegistryError):
            verify_prompt_registry(self.root)

    def test_duplicate_version_or_path_is_rejected(self):
        (self.root / "v2.txt").write_bytes(self.prompt.read_bytes())
        for change in (
            {"path": "v2.txt"},
            {"version": "fixture-v2"},
        ):
            with self.subTest(change=change):
                self.write_registry([
                    self.record,
                    {**self.record, **change},
                ])
                with self.assertRaises(PromptRegistryError):
                    verify_prompt_registry(self.root)

    def test_missing_invalid_or_escaping_metadata_is_rejected(self):
        for change in (
            {"path": "../v1.txt"},
            {"path": "/v1.txt"},
            {"path": "missing.txt"},
            {"sha256": "invalid"},
            {"version": ""},
        ):
            with self.subTest(change=change):
                self.write_registry([{**self.record, **change}])
                with self.assertRaises(PromptRegistryError):
                    verify_prompt_registry(self.root)
        (self.root / "registry.json").unlink()
        with self.assertRaises(PromptRegistryError):
            verify_prompt_registry(self.root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
