"""DE-T-032 F-04: authoritative embedding config and vector dimension binding."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from duplicates.config import (  # noqa: E402
    AuthoritativeConfigError,
    authoritative_embedding_config,
    authoritative_model_identity,
    authoritative_vector_size,
)
from duplicates.cosine import cosine_similarity  # noqa: E402
from duplicates.engine import DuplicateEngineError, compare_records  # noqa: E402


class AuthoritativeConfigTests(unittest.TestCase):
    def test_real_shared_config_is_loaded_without_hardcoded_values(self):
        cfg = authoritative_embedding_config()
        doc = json.loads(
            (Path(__file__).resolve().parents[2] / "config" / "embeddings.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(cfg.model_id, doc["modelId"])
        self.assertEqual(cfg.version, doc["version"])
        self.assertEqual(cfg.model_slug, doc["modelSlug"])
        self.assertEqual(cfg.vector_size, doc["vectorSize"])
        identity = authoritative_model_identity(cfg)
        self.assertEqual(identity, {"modelId": cfg.model_id, "revision": cfg.version})
        self.assertEqual(authoritative_vector_size(cfg), cfg.vector_size)

    def test_unreadable_config_fails_closed(self):
        with self.assertRaises(AuthoritativeConfigError):
            authoritative_embedding_config(Path("/nonexistent/embeddings.json"))

    def test_vector_dimension_must_match_authoritative_dimension(self):
        dim = authoritative_vector_size(authoritative_embedding_config())
        valid = [0.0] * dim
        valid[0] = 1.0
        self.assertAlmostEqual(
            cosine_similarity(valid, valid, expected_dimension=dim), 1.0
        )
        for bad_vector in (valid[:-1], valid + [0.0], []):
            with self.subTest(length=len(bad_vector)):
                with self.assertRaises(ValueError):
                    cosine_similarity(bad_vector, bad_vector, expected_dimension=dim)
        for bad_dim in (0, -1, 1.5, True, "4"):
            with self.subTest(expected_dimension=bad_dim):
                with self.assertRaises(ValueError):
                    cosine_similarity(valid, valid, expected_dimension=bad_dim)

    def test_engine_binds_expected_dimension(self):
        dim = authoritative_vector_size(authoritative_embedding_config())
        valid = [0.0] * dim
        valid[0] = 1.0
        result = compare_records(
            "alpha",
            "beta",
            vector_pair=(valid, valid),
            expected_dimension=dim,
        )
        self.assertEqual(result["expectedVectorDimension"], dim)
        self.assertEqual(result["classification"], "candidate_near_duplicate")
        with self.assertRaises(DuplicateEngineError):
            compare_records(
                "alpha",
                "beta",
                vector_pair=(valid[:-1], valid[:-1]),
                expected_dimension=dim,
            )


if __name__ == "__main__":
    unittest.main()
