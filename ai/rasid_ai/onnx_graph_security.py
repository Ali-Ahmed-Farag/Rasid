"""Validate the supported local ONNX graph before runtime loading."""

from pathlib import Path
import re

from rasid_ai.asset_integrity import reject_symlink_ancestors


class OnnxGraphError(RuntimeError):
    """Reject unsupported or unsafe ONNX assets."""


ALLOWED_EXTERNAL_FILES = frozenset({
    "model.onnx_data",
    "Constant_7_attr__value",
})

ALLOWED_DOMAINS = frozenset({
    "",
    "ai.onnx",
})


def validate_onnx_graph(model_path: Path) -> None:
    """Inspect graph metadata without loading external tensor data."""

    try:
        import onnx

        if model_path.is_symlink() or not model_path.is_file():
            raise ValueError("Invalid model file.")

        if model_path.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("Graph metadata exceeds limit.")

        reject_symlink_ancestors(model_path)
        root = model_path.parent.resolve()

        model = onnx.load(
            str(model_path),
            load_external_data=False,
        )

        if model.functions or model.training_info:
            raise ValueError("Unsupported graph features.")

        if any(
            item.domain not in ALLOWED_DOMAINS
            for item in model.opset_import
        ):
            raise ValueError("Unsupported operator domain.")

        def inspect_tensor(tensor):
            external = list(tensor.external_data)

            if not external:
                if tensor.data_location == onnx.TensorProto.EXTERNAL:
                    raise ValueError("Missing external metadata.")
                return

            if tensor.data_location != onnx.TensorProto.EXTERNAL:
                raise ValueError("Invalid tensor storage.")

            metadata = {}

            for item in external:
                if item.key in metadata:
                    raise ValueError("Duplicate external metadata.")

                metadata[item.key] = item.value

            if set(metadata) - {
                "location", "offset", "length", "checksum"
            }:
                raise ValueError("Unsupported external metadata.")

            location = metadata.get("location")

            if location not in ALLOWED_EXTERNAL_FILES:
                raise ValueError("Unsupported external file.")

            target = root / location

            if (
                target.is_symlink()
                or not target.is_file()
                or target.resolve().parent != root
            ):
                raise ValueError("Invalid external file.")

            def parse_number(value):
                if re.fullmatch(r"[0-9]{1,20}", value) is None:
                    raise ValueError("Invalid tensor range.")

                return int(value)

            size = target.stat().st_size

            offset = parse_number(
                metadata.get("offset", "0")
            )

            length = parse_number(
                metadata.get("length", str(size - offset))
            )

            if (
                offset >= size
                or length <= 0
                or offset + length > size
            ):
                raise ValueError("External tensor out of bounds.")

        def inspect_sparse(sparse):
            inspect_tensor(sparse.values)
            inspect_tensor(sparse.indices)

        def inspect_graph(graph):
            for tensor in graph.initializer:
                inspect_tensor(tensor)

            for sparse in graph.sparse_initializer:
                inspect_sparse(sparse)

            for node in graph.node:

                if node.domain not in ALLOWED_DOMAINS:
                    raise ValueError("Unsupported node domain.")

                for attr in node.attribute:

                    if attr.HasField("t"):
                        inspect_tensor(attr.t)

                    for tensor in attr.tensors:
                        inspect_tensor(tensor)

                    if attr.HasField("sparse_tensor"):
                        inspect_sparse(attr.sparse_tensor)

                    for sparse in attr.sparse_tensors:
                        inspect_sparse(sparse)

                    if attr.HasField("g"):
                        inspect_graph(attr.g)

                    for nested in attr.graphs:
                        inspect_graph(nested)

        inspect_graph(model.graph)

    except Exception:
        raise OnnxGraphError(
            "ONNX graph validation failed."
        ) from None
