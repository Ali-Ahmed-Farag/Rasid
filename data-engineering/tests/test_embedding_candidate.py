"""DE-T-063: candidate configuration, DS manifest verification, contract.

Config/manifest fixtures are synthetic temp files; the only real files
read are the repo's own DE candidate config and the DS candidate
manifest (read-only cross-check, no weights involved).
"""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sources.embedding_candidate import (  # noqa: E402
    DS_EMBEDDING_CONTRACT,
    CandidateConfig,
    CandidateConfigError,
    default_config_path,
    load_candidate_config,
    load_ds_manifest,
    verify_against_ds_manifest,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DS_MANIFEST = REPO_ROOT / "ai" / "model-assets" / "bge-m3-candidate.json"
REV = "5617a9f61b028005a4858fdac845db406aefb181"
VALID = {"modelId": "BAAI/bge-m3", "version": REV, "modelSlug": "bge-m3", "vectorSize": 1024}


def manifest_doc(**overrides) -> dict:
    doc = {
        "asset": {
            "modelId": "BAAI/bge-m3",
            "modelSlug": "bge-m3",
            "revision": REV,
            "license": "MIT",
        },
        "files": {f"file{i}.bin": "a" * 64 for i in range(13)},
    }
    doc.update(overrides)
    return doc


class TempMixin(unittest.TestCase):
    def setUp(self) -> None:
        super().setUp()  # type: ignore[misc]
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def write_json(self, doc: object, name: str = "c.json") -> Path:
        p = self.dir / name
        p.write_text(json.dumps(doc), encoding="utf-8")
        return p


class RealFilesTests(unittest.TestCase):
    def test_de_candidate_config_loads(self) -> None:
        cfg = load_candidate_config()
        self.assertEqual(cfg.model_id, "BAAI/bge-m3")
        self.assertEqual(cfg.version, REV)
        self.assertEqual(cfg.model_slug, "bge-m3")
        self.assertEqual(cfg.vector_size, 1024)

    def test_real_ds_manifest_verifies_against_de_config(self) -> None:
        cfg = load_candidate_config()
        manifest = load_ds_manifest(DS_MANIFEST)
        verify_against_ds_manifest(cfg, manifest)  # must not raise
        self.assertEqual(manifest.license_id, "MIT")
        self.assertEqual(manifest.file_count, 13)


class ConfigValidationTests(TempMixin):
    def assert_bad(self, doc: object) -> None:
        with self.assertRaises(CandidateConfigError):
            load_candidate_config(self.write_json(doc))

    def test_valid_synthetic_config_loads(self) -> None:
        cfg = load_candidate_config(self.write_json(dict(VALID)))
        self.assertEqual(cfg, CandidateConfig("BAAI/bge-m3", REV, "bge-m3", 1024))

    def test_missing_and_extra_fields_rejected(self) -> None:
        doc = dict(VALID); del doc["version"]
        self.assert_bad(doc)
        doc = dict(VALID); doc["license"] = "MIT"
        self.assert_bad(doc)

    def test_revision_format_enforced(self) -> None:
        for bad in (REV[:-1], REV.upper(), "v" + REV, REV + "0", "z" * 40, 123):
            doc = dict(VALID); doc["version"] = bad
            self.assert_bad(doc)

    def test_slug_and_size_rules(self) -> None:
        for field, bad in (
            ("modelSlug", "BGE_M3"), ("modelSlug", ""), ("modelSlug", "bge m3"),
            ("vectorSize", 0), ("vectorSize", -1024), ("vectorSize", True),
            ("vectorSize", "1024"), ("vectorSize", 1024.0),
            ("modelId", ""), ("modelId", 7),
        ):
            doc = dict(VALID); doc[field] = bad
            self.assert_bad(doc)

    def test_missing_file_and_bad_json(self) -> None:
        with self.assertRaises(CandidateConfigError):
            load_candidate_config(self.dir / "absent.json")
        p = self.dir / "bad.json"
        p.write_text("{not json", encoding="utf-8")
        with self.assertRaises(CandidateConfigError):
            load_candidate_config(p)


class ManifestVerificationTests(TempMixin):
    def _cfg(self) -> CandidateConfig:
        return load_candidate_config(self.write_json(dict(VALID)))

    def _manifest(self, doc: dict):
        return load_ds_manifest(self.write_json(doc, "m.json"))

    def test_identity_mismatches_rejected(self) -> None:
        cfg = self._cfg()
        for field, bad in (("modelId", "BAAI/other"), ("modelSlug", "other"), ("revision", "0" * 40)):
            doc = manifest_doc()
            doc["asset"][field] = bad
            with self.assertRaises(CandidateConfigError):
                verify_against_ds_manifest(cfg, self._manifest(doc))

    def test_bad_hash_format_rejected(self) -> None:
        doc = manifest_doc()
        doc["files"]["file0.bin"] = "xyz"
        with self.assertRaises(CandidateConfigError):
            self._manifest(doc)

    def test_wrong_file_count_rejected_at_verification(self) -> None:
        doc = manifest_doc()
        doc["files"] = {f"file{i}.bin": "b" * 64 for i in range(12)}
        manifest = self._manifest(doc)  # structurally valid, wrong count for this candidate
        with self.assertRaises(CandidateConfigError):
            verify_against_ds_manifest(self._cfg(), manifest)

    def test_missing_license_rejected(self) -> None:
        doc = manifest_doc()
        del doc["asset"]["license"]
        with self.assertRaises(CandidateConfigError):
            self._manifest(doc)


class ContractTests(unittest.TestCase):
    def test_ds_embedding_contract_values(self) -> None:
        c = DS_EMBEDDING_CONTRACT
        self.assertIsNone(c.query_prefix)
        self.assertIsNone(c.passage_prefix)
        self.assertTrue(c.add_special_tokens)
        self.assertEqual(c.truncation_direction, "right")
        self.assertEqual(c.max_tokens_default, 512)
        self.assertIn("cls", c.pooling)
        self.assertEqual(c.normalization, "l2 unit length")
        self.assertEqual(c.max_input_characters, 16_384)
        self.assertEqual(c.max_input_bytes, 65_536)
        self.assertEqual(c.device, "cpu")
        self.assertTrue(c.offline_only)
        self.assertFalse(c.trust_remote_code)

    def test_default_config_path_is_shared_canonical(self) -> None:
        p = default_config_path()
        self.assertTrue(str(p).endswith("config/embeddings.json"))
        self.assertNotIn("contracts/embeddings", str(p))

    def test_shared_config_exact_shape_and_values(self) -> None:
        doc = json.loads(default_config_path().read_text(encoding="utf-8"))
        self.assertEqual(
            doc,
            {
                "modelId": "BAAI/bge-m3",
                "version": REV,
                "modelSlug": "bge-m3",
                "vectorSize": 1024,
            },
        )

    def test_consumers_do_not_modify_shared_config(self) -> None:
        path = default_config_path()
        before = path.read_bytes()
        cfg = load_candidate_config()
        verify_against_ds_manifest(cfg, load_ds_manifest(DS_MANIFEST))
        self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
