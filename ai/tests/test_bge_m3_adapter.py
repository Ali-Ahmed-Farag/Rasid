"""Verify candidate adapter boundaries and graph security."""

import tempfile
import unittest
from pathlib import Path

from rasid_ai.bge_m3_adapter import (
    BgeM3AdapterError,
    create_bge_m3_encoder,
    normalize_vector,
)

from rasid_ai.onnx_graph_security import (
    OnnxGraphError,
    validate_onnx_graph,
)

try:
    import numpy as np
    import onnx
    from onnx import helper, TensorProto
    HAS_DEPENDENCIES = True
except ImportError:
    HAS_DEPENDENCIES = False


class AdapterPolicyTests(unittest.TestCase):

    def test_rejects_remote_loading(self):
        with self.assertRaises(BgeM3AdapterError):
            create_bge_m3_encoder(
                model_path=Path("/missing"),
                local_files_only=False,
                trust_remote_code=False,
                device="cpu",
            )

    def test_rejects_remote_code(self):
        with self.assertRaises(BgeM3AdapterError):
            create_bge_m3_encoder(
                model_path=Path("/missing"),
                local_files_only=True,
                trust_remote_code=True,
                device="cpu",
            )

    def test_rejects_gpu(self):
        with self.assertRaises(BgeM3AdapterError):
            create_bge_m3_encoder(
                model_path=Path("/missing"),
                local_files_only=True,
                trust_remote_code=False,
                device="cuda",
            )

    def test_rejects_invalid_limits(self):
        for limit in (0, 1, 513, True, "512"):
            with self.subTest(limit=limit):
                with self.assertRaises(BgeM3AdapterError):
                    create_bge_m3_encoder(
                        model_path=Path("/missing"),
                        local_files_only=True,
                        trust_remote_code=False,
                        device="cpu",
                        max_tokens=limit,
                    )

    def test_rejects_missing_snapshot(self):
        with self.assertRaises(BgeM3AdapterError):
            create_bge_m3_encoder(
                model_path=Path("/missing"),
                local_files_only=True,
                trust_remote_code=False,
                device="cpu",
            )


@unittest.skipUnless(
    HAS_DEPENDENCIES, "ONNX dependencies unavailable"
)
class VectorTests(unittest.TestCase):

    def test_normalization(self):
        vector = normalize_vector(np.ones(1024))

        self.assertEqual(len(vector), 1024)
        self.assertIsInstance(vector, tuple)
        self.assertAlmostEqual(
            float(np.linalg.norm(vector)), 1.0, places=5
        )

    def test_invalid_dimension(self):
        with self.assertRaises(ValueError):
            normalize_vector(np.ones(768))

    def test_zero_vector(self):
        with self.assertRaises(ValueError):
            normalize_vector(np.zeros(1024))

    def test_nan_vector(self):
        with self.assertRaises(ValueError):
            normalize_vector(np.full(1024, np.nan))

    def test_infinite_vector(self):
        with self.assertRaises(ValueError):
            normalize_vector(np.full(1024, np.inf))


@unittest.skipUnless(
    HAS_DEPENDENCIES, "ONNX dependencies unavailable"
)
class GraphSecurityTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.path = self.root / "model.onnx"

        (self.root / "model.onnx_data").write_bytes(
            b"\x00" * 16
        )

    def save_graph(
        self,
        location="model.onnx_data",
        offset="0",
        length="4",
        domain="",
    ):
        tensor = TensorProto()

        tensor.name = "weight"
        tensor.data_type = TensorProto.FLOAT
        tensor.dims.extend([1])
        tensor.data_location = TensorProto.EXTERNAL

        for key, value in (
            ("location", location),
            ("offset", offset),
            ("length", length),
        ):
            entry = tensor.external_data.add()
            entry.key = key
            entry.value = value

        graph = helper.make_graph(
            [
                helper.make_node(
                    "Identity",
                    ["weight"],
                    ["output"],
                    domain=domain,
                )
            ],
            "test",
            [],
            [
                helper.make_tensor_value_info(
                    "output", TensorProto.FLOAT, [1]
                )
            ],
            initializer=[tensor],
        )

        model = helper.make_model(
            graph,
            opset_imports=[
                helper.make_opsetid("", 11)
            ],
        )

        self.path.write_bytes(
            model.SerializeToString()
        )

    def test_valid_external_data(self):
        self.save_graph()
        validate_onnx_graph(self.path)

    def test_path_traversal(self):
        self.save_graph(location="../outside")

        with self.assertRaises(OnnxGraphError):
            validate_onnx_graph(self.path)

    def test_absolute_path(self):
        self.save_graph(location="/tmp/outside")

        with self.assertRaises(OnnxGraphError):
            validate_onnx_graph(self.path)

    def test_out_of_bounds(self):
        self.save_graph(offset="15", length="4")

        with self.assertRaises(OnnxGraphError):
            validate_onnx_graph(self.path)

    def test_negative_offset(self):
        self.save_graph(offset="-1")

        with self.assertRaises(OnnxGraphError):
            validate_onnx_graph(self.path)

    def test_custom_operator_domain(self):
        self.save_graph(domain="custom")

        with self.assertRaises(OnnxGraphError):
            validate_onnx_graph(self.path)

    def test_missing_external_data(self):
        self.save_graph()

        (self.root / "model.onnx_data").unlink()

        with self.assertRaises(OnnxGraphError):
            validate_onnx_graph(self.path)

    def test_external_symlink(self):
        self.save_graph()

        target = self.root / "model.onnx_data"
        target.unlink()

        other = self.root / "other"
        other.write_bytes(b"\x00" * 16)

        target.symlink_to(other)

        with self.assertRaises(OnnxGraphError):
            validate_onnx_graph(self.path)


if __name__ == "__main__":
    unittest.main()
