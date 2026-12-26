"""DE-T-063 slice: provisional BGE-M3 candidate configuration + verification.

Canonical shared definition: `config/embeddings.json` at the
repository root, created under the partial TD-AI-02 approval
(Backend 2 still owns the Compose mount/G9 wiring; TD-AI-02 is not
fully closed). This module reads that shared file as its default
configuration and verifies it against the DS candidate manifest
(`ai/model-assets/bge-m3-candidate.json`) read-only. Consumers must
never modify the shared file at runtime. The earlier provisional
DE-local candidate file was superseded by the shared file and
removed, so only one source of truth remains.

No encoder is implemented here: embedding generation belongs to the
future DE pipelines tasks and must replicate the documented contract
below exactly (same pinned snapshot, tokenizer settings, pooling and
normalization) or vectors will diverge from `rasid-ai` query encoding.
The PII implementation is not imported or modified by this module.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

CONFIG_FIELDS = frozenset({"modelId", "version", "modelSlug", "vectorSize"})
_REVISION_RE = re.compile(r"[0-9a-f]{40}")
_SLUG_RE = re.compile(r"[a-z0-9-]+")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
EXPECTED_MANIFEST_FILES = 13


class CandidateConfigError(ValueError):
    """Candidate configuration or manifest verification failed (fail-closed)."""


@dataclass(frozen=True)
class CandidateConfig:
    model_id: str
    version: str
    model_slug: str
    vector_size: int


@dataclass(frozen=True)
class DsManifest:
    model_id: str
    revision: str
    model_slug: str
    license_id: str
    file_count: int


def default_config_path() -> Path:
    """Canonical shared configuration path (repo-root `config/embeddings.json`)."""
    return Path(__file__).resolve().parents[2] / "config" / "embeddings.json"


def _read_json(path: Path, label: str) -> object:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise CandidateConfigError(f"{label} unreadable: {path} ({exc.strerror})") from None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise CandidateConfigError(f"{label} is not valid UTF-8 JSON: {path}") from None


def _require_exact_keys(doc: dict, expected: frozenset[str], label: str) -> None:
    got = frozenset(doc)
    if got != expected:
        missing = sorted(expected - got)
        unknown = sorted(str(k) for k in got - expected)
        raise CandidateConfigError(
            f"{label}: keys must be exactly {sorted(expected)}"
            + (f" (missing: {', '.join(missing)})" if missing else "")
            + (f" (unknown: {', '.join(unknown)})" if unknown else "")
        )


def _non_empty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def load_candidate_config(path: str | Path | None = None) -> CandidateConfig:
    """Load and validate the four-field DE candidate configuration.

    Rules mirror the DS loader (`embeddings_config.py`) and add the
    DE-T-063 requirements: exactly the four fields, a pinned revision
    in 40-character lowercase hex form, and a positive integer size.
    """
    p = Path(path) if path is not None else default_config_path()
    doc = _read_json(p, "candidate config")
    if not isinstance(doc, dict):
        raise CandidateConfigError("candidate config: expected an object")
    _require_exact_keys(doc, CONFIG_FIELDS, "candidate config")

    model_id = doc["modelId"]
    version = doc["version"]
    model_slug = doc["modelSlug"]
    vector_size = doc["vectorSize"]
    if not _non_empty_str(model_id):
        raise CandidateConfigError("candidate config: modelId must be a non-empty string")
    if not isinstance(version, str) or _REVISION_RE.fullmatch(version) is None:
        raise CandidateConfigError(
            "candidate config: version must be a 40-character lowercase hex commit SHA"
        )
    if not isinstance(model_slug, str) or _SLUG_RE.fullmatch(model_slug) is None:
        raise CandidateConfigError("candidate config: modelSlug must match [a-z0-9-]+")
    if type(vector_size) is not int or vector_size <= 0:
        raise CandidateConfigError("candidate config: vectorSize must be a positive integer")
    return CandidateConfig(
        model_id=model_id, version=version, model_slug=model_slug, vector_size=vector_size
    )


def load_ds_manifest(path: str | Path) -> DsManifest:
    """Load and structurally validate the DS candidate manifest (read-only).

    Validates formats only (identity strings, 40-hex revision, declared
    licence string, and SHA-256 hex format of every registered file).
    No file hashes are recomputed here: the weights are not present
    locally and no checksum is invented.
    """
    p = Path(path)
    doc = _read_json(p, "DS candidate manifest")
    if not isinstance(doc, dict):
        raise CandidateConfigError("DS candidate manifest: expected an object")
    _require_exact_keys(doc, frozenset({"asset", "files"}), "DS candidate manifest")
    asset = doc["asset"]
    files = doc["files"]
    if not isinstance(asset, dict):
        raise CandidateConfigError("DS candidate manifest: asset must be an object")
    _require_exact_keys(
        asset, frozenset({"modelId", "modelSlug", "revision", "license"}), "manifest asset"
    )
    for key in ("modelId", "modelSlug", "revision", "license"):
        if not _non_empty_str(asset[key]):
            raise CandidateConfigError(f"manifest asset.{key}: must be a non-empty string")
    if _REVISION_RE.fullmatch(asset["revision"]) is None:
        raise CandidateConfigError("manifest asset.revision: must be 40 lowercase hex characters")
    if _SLUG_RE.fullmatch(asset["modelSlug"]) is None:
        raise CandidateConfigError("manifest asset.modelSlug: must match [a-z0-9-]+")
    if not isinstance(files, dict) or not files:
        raise CandidateConfigError("DS candidate manifest: files must be a non-empty object")
    for name, digest in files.items():
        if not _non_empty_str(name):
            raise CandidateConfigError("DS candidate manifest: file names must be non-empty")
        if not isinstance(digest, str) or _SHA256_RE.fullmatch(digest) is None:
            raise CandidateConfigError(
                f"DS candidate manifest: file {name} hash must be 64 lowercase hex characters"
            )
    return DsManifest(
        model_id=asset["modelId"],
        revision=asset["revision"],
        model_slug=asset["modelSlug"],
        license_id=asset["license"],
        file_count=len(files),
    )


def verify_against_ds_manifest(config: CandidateConfig, manifest: DsManifest) -> None:
    """Reject any identity/dimension drift between DE config and DS manifest."""
    if config.model_id != manifest.model_id:
        raise CandidateConfigError("candidate identity mismatch: modelId differs from DS manifest")
    if config.model_slug != manifest.model_slug:
        raise CandidateConfigError("candidate identity mismatch: modelSlug differs from DS manifest")
    if config.version != manifest.revision:
        raise CandidateConfigError("candidate identity mismatch: version/revision differs from DS manifest")
    if manifest.file_count != EXPECTED_MANIFEST_FILES:
        raise CandidateConfigError(
            f"candidate manifest: expected {EXPECTED_MANIFEST_FILES} registered files, got {manifest.file_count}"
        )


@dataclass(frozen=True)
class EmbeddingContract:
    """Encoding contract extracted from the DS implementation (no encoder here)."""

    query_prefix: str | None
    passage_prefix: str | None
    semantic_preprocessing: str
    add_special_tokens: bool
    padding: str
    truncation_direction: str
    max_tokens_default: int
    pooling: str
    normalization: str
    max_input_characters: int
    max_input_bytes: int
    device: str
    offline_only: bool
    trust_remote_code: bool


DS_EMBEDDING_CONTRACT = EmbeddingContract(
    query_prefix=None,
    passage_prefix=None,
    semantic_preprocessing="none (tokenizer only, after input validation)",
    add_special_tokens=True,
    padding="none (single-sequence, batch size 1)",
    truncation_direction="right",
    max_tokens_default=512,
    pooling="cls (token_embeddings[0,0])",
    normalization="l2 unit length",
    max_input_characters=16_384,
    max_input_bytes=65_536,
    device="cpu",
    offline_only=True,
    trust_remote_code=False,
)
