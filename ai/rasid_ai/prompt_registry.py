"""Verify the local prompt inventory without selecting release components."""

import hashlib
import json
from pathlib import Path, PurePosixPath


class PromptRegistryError(ValueError):
    """The prompt inventory or an expected prompt is invalid."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key.")
        result[key] = value
    return result


def verify_prompt_registry(root: Path) -> dict[str, str]:
    """Return version-to-text after checking all local .txt prompts.

    Canonical text uses strict UTF-8 with CRLF and CR normalized to LF.
    Spaces and the final newline are significant. A BOM is rejected.
    """
    try:
        root = root.resolve(strict=True)
        registry = json.loads(
            (root / "registry.json").read_text(encoding="utf-8"),
            object_pairs_hook=_unique_object,
        )
        if set(registry) != {"format_version", "prompts"}:
            raise ValueError("Invalid registry fields.")
        if type(registry["format_version"]) is not int or registry["format_version"] != 1:
            raise ValueError("Unsupported registry format.")
        entries = registry["prompts"]
        if type(entries) is not list or not entries:
            raise ValueError("Missing prompt entries.")
        paths, texts = set(), {}
        for entry in entries:
            if type(entry) is not dict or set(entry) != {"version", "path", "sha256"}:
                raise ValueError("Invalid prompt entry.")
            version, relative, expected = (entry[k] for k in ("version", "path", "sha256"))
            if any(type(v) is not str or not v.strip() for v in (version, relative, expected)):
                raise ValueError("Missing prompt metadata.")
            path = PurePosixPath(relative)
            if path.is_absolute() or ".." in path.parts or "\\" in relative or path.suffix != ".txt":
                raise ValueError("Invalid prompt path.")
            resolved = (root / relative).resolve(strict=True)
            resolved.relative_to(root)
            if version in texts or resolved in paths:
                raise ValueError("Duplicate prompt version or path.")
            text = resolved.read_text(encoding="utf-8")
            if not text.strip() or text.startswith("\ufeff"):
                raise ValueError("Invalid prompt text.")
            if hashlib.sha256(text.encode("utf-8")).hexdigest() != expected:
                raise ValueError("Prompt hash mismatch.")
            paths.add(resolved)
            texts[version] = text
        actual = {p.resolve(strict=True) for p in root.rglob("*.txt") if p.is_file()}
        if paths != actual:
            raise ValueError("Prompt inventory mismatch.")
        return texts
    except (OSError, ValueError, TypeError, KeyError, AttributeError, UnicodeError, RuntimeError):
        raise PromptRegistryError("Invalid prompt registry or prompt content.") from None
