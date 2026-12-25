"""Offline CPU adapter for the provisional pinned BGE-M3 model."""

from pathlib import Path
from threading import Lock

from rasid_ai.asset_integrity import reject_symlink_ancestors

from rasid_ai.embedding_input import validate_embedding_input
from rasid_ai.onnx_graph_security import validate_onnx_graph


VECTOR_SIZE = 1024
DEFAULT_MAX_TOKENS = 512
DEFAULT_THREADS = 1

CANDIDATE_REVISION = (
    "5617a9f61b028005a4858fdac845db406aefb181"
)


class BgeM3AdapterError(RuntimeError):
    """Reject unsuccessful local embedding operations."""


def normalize_vector(vector):
    """Return a finite, unit-length dense embedding."""

    import numpy as np

    vector = np.asarray(vector, dtype=np.float32)

    if (
        vector.shape != (VECTOR_SIZE,)
        or not np.isfinite(vector).all()
    ):
        raise ValueError("Invalid embedding output.")

    norm = float(np.linalg.norm(vector))

    if not np.isfinite(norm) or norm <= 0:
        raise ValueError("Invalid embedding norm.")

    normalized = vector / norm

    if not np.isclose(
        np.linalg.norm(normalized),
        1.0,
        atol=1e-5,
    ):
        raise ValueError("Normalization failed.")

    return tuple(float(value) for value in normalized)


def create_bge_m3_encoder(
    *,
    model_path: Path,
    local_files_only: bool,
    trust_remote_code: bool,
    device: str,
    max_tokens: int = DEFAULT_MAX_TOKENS,
    threads: int = DEFAULT_THREADS,
):
    """Create an encoder from an already verified local snapshot."""

    try:
        if (
            local_files_only is not True
            or trust_remote_code is not False
            or device != "cpu"
        ):
            raise ValueError("Unsafe runtime configuration.")

        if (
            type(max_tokens) is not int
            or not 2 <= max_tokens <= 512
        ):
            raise ValueError("Invalid token limit.")

        if type(threads) is not int or threads not in (1, 2):
            raise ValueError("Invalid CPU thread count.")

        if (
            model_path.name != f"bge-m3-{CANDIDATE_REVISION}"
            or model_path.is_symlink()
            or not model_path.is_dir()
        ):
            raise ValueError("Unsupported model snapshot.")

        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        graph_path = model_path / "onnx/model.onnx"
        tokenizer_path = model_path / "onnx/tokenizer.json"

        reject_symlink_ancestors(tokenizer_path)
        validate_onnx_graph(graph_path)

        if (
            tokenizer_path.is_symlink()
            or not tokenizer_path.is_file()
        ):
            raise ValueError("Invalid tokenizer file.")

        ort.disable_telemetry_events()

        tokenizer = Tokenizer.from_file(
            str(tokenizer_path)
        )

        tokenizer.no_padding()

        tokenizer.enable_truncation(
            max_length=max_tokens,
            direction="right",
        )

        options = ort.SessionOptions()

        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL

        options.graph_optimization_level = (
            ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        )

        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False

        session = ort.InferenceSession(
            str(graph_path),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

        if session.get_providers() != ["CPUExecutionProvider"]:
            raise ValueError("Unexpected execution provider.")

        inputs = {
            item.name: item.type
            for item in session.get_inputs()
        }

        if inputs != {
            "input_ids": "tensor(int64)",
            "attention_mask": "tensor(int64)",
        }:
            raise ValueError("Unexpected model inputs.")

        outputs = {
            item.name: item
            for item in session.get_outputs()
        }

        if set(outputs) != {
            "token_embeddings", "sentence_embedding"
        }:
            raise ValueError("Unexpected model outputs.")

        token_output = outputs["token_embeddings"]

        if (
            token_output.type != "tensor(float)"
            or len(token_output.shape) != 3
            or token_output.shape[-1] != VECTOR_SIZE
        ):
            raise ValueError("Unexpected token embedding shape.")

        lock = Lock()

        def encode(text):
            try:
                validate_embedding_input(text)

                with lock:
                    encoded = tokenizer.encode(
                        text,
                        add_special_tokens=True,
                    )

                    count = len(encoded.ids)

                    if (
                        not 2 <= count <= max_tokens
                        or encoded.ids[0] != 0
                        or encoded.ids[-1] != 2
                        or len(encoded.attention_mask) != count
                        or any(
                            value != 1
                            for value in encoded.attention_mask
                        )
                    ):
                        raise ValueError("Invalid token sequence.")

                    inputs = {
                        "input_ids": np.asarray(
                            [encoded.ids], dtype=np.int64
                        ),
                        "attention_mask": np.asarray(
                            [encoded.attention_mask],
                            dtype=np.int64,
                        ),
                    }

                    tokens = session.run(
                        ["token_embeddings"],
                        inputs,
                    )[0]

                    if tokens.shape != (
                        1, count, VECTOR_SIZE
                    ):
                        raise ValueError("Unexpected output shape.")

                    return normalize_vector(tokens[0, 0])

            except Exception:
                raise BgeM3AdapterError(
                    "Local embedding generation failed."
                ) from None

        return encode

    except Exception:
        raise BgeM3AdapterError(
            "Local embedding initialization failed."
        ) from None
