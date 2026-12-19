"""Validate retrieval vectors using fictional dimensions only."""

import unittest

from rasid_ai.embeddings_config import EmbeddingsConfig, EmbeddingsConfigError
from rasid_ai.retrieval_vectors import (
    RetrievalValidationError,
    validate_query_vector,
    verify_retrieval_dimensions,
)


class RetrievalVectorTests(unittest.TestCase):
    def setUp(self):
        self.config = EmbeddingsConfig("fictional-test-model", 3, model_id="fictional/model", version="fictional-revision")

    def test_matching_model_and_collection_dimensions_pass(self):
        verify_retrieval_dimensions(
            self.config, model_dimension=3, collection_dimension=3
        )

    def test_either_dimension_mismatch_fails(self):
        for model_dimension, collection_dimension in ((2, 3), (3, 2)):
            with self.subTest(
                model=model_dimension, collection=collection_dimension
            ):
                with self.assertRaises(EmbeddingsConfigError):
                    verify_retrieval_dimensions(
                        self.config,
                        model_dimension=model_dimension,
                        collection_dimension=collection_dimension,
                    )

    def test_invalid_actual_dimensions_fail(self):
        for dimension in (True, 0, -1, None, "3"):
            with self.subTest(dimension=dimension):
                with self.assertRaises(EmbeddingsConfigError):
                    verify_retrieval_dimensions(
                        self.config,
                        model_dimension=dimension,
                        collection_dimension=3,
                    )

    def test_numeric_vector_is_detached_without_rescaling(self):
        vector = [1, 0.5, -2]
        result = validate_query_vector(vector, config=self.config)
        self.assertEqual(result, (1.0, 0.5, -2.0))
        vector[0] = 99
        self.assertEqual(result[0], 1.0)

    def test_wrong_shape_and_nonfinite_values_fail(self):
        for vector in (
            [], [1, 2], [1, 2, 3, 4], (1, 2, 3),
            [True, 1, 2], ["1", 1, 2], [[1], 1, 2],
            [float("nan"), 1, 2], [float("inf"), 1, 2],
        ):
            with self.subTest(vector=vector):
                with self.assertRaises(RetrievalValidationError):
                    validate_query_vector(vector, config=self.config)

    def test_errors_do_not_echo_invalid_vector_content(self):
        with self.assertRaises(RetrievalValidationError) as caught:
            validate_query_vector(
                ["fictional-private-sentinel", 1, 2],
                config=self.config,
            )
        self.assertEqual(
            str(caught.exception), "Retrieval data validation failed."
        )
        self.assertIsNone(caught.exception.__context__)


if __name__ == "__main__":
    unittest.main(verbosity=2)
