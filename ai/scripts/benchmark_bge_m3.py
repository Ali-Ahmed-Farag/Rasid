"""Isolated CPU benchmark for the pinned BGE-M3 candidate."""

import argparse
import hashlib
import json
import resource
import time
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
VECTOR_SIZE = 1024

SAMPLES = {
    "english": (
        "Synthetic verification of multilingual retrieval. "
    ),
    "arabic": (
        "هذا نص تجريبي لاختبار استرجاع المعلومات. "
    ),
    "egyptian": (
        "إحنا بنجرب الموديل عشان نتأكد إنه شغال كويس. "
    ),
    "mixed": (
        "اختبار multilingual retrieval باللغة العربية. "
    ),
}


def peak_rss_mib():
    return resource.getrusage(
        resource.RUSAGE_SELF
    ).ru_maxrss / 1024


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--threads",
        type=int,
        choices=(1, 2),
        required=True,
    )

    parser.add_argument(
        "--runs",
        type=int,
        default=5,
    )

    args = parser.parse_args()

    if args.runs < 1:
        parser.error("--runs must be positive")

    ort.disable_telemetry_events()

    root = Path("/models")
    snapshot = root / f"bge-m3-{REVISION}"

    manifest = json.loads(
        (root / "bge-m3-candidate-manifest.json").read_text()
    )

    assert manifest["asset"]["revision"] == REVISION

    for name, expected in manifest["files"].items():
        with (snapshot / name).open("rb") as source:
            assert hashlib.file_digest(
                source, "sha256"
            ).hexdigest() == expected

    print("PASS: Candidate integrity verified")

    tokenizer = Tokenizer.from_file(
        str(snapshot / "onnx/tokenizer.json")
    )

    tokenizer.no_padding()

    options = ort.SessionOptions()

    options.intra_op_num_threads = args.threads
    options.inter_op_num_threads = 1

    options.execution_mode = (
        ort.ExecutionMode.ORT_SEQUENTIAL
    )

    options.graph_optimization_level = (
        ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
    )

    options.enable_cpu_mem_arena = False
    options.enable_mem_pattern = False

    started = time.perf_counter()

    session = ort.InferenceSession(
        str(snapshot / "onnx/model.onnx"),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )

    startup = time.perf_counter() - started

    assert session.get_providers() == [
        "CPUExecutionProvider"
    ]

    print(json.dumps({
        "event": "startup",
        "threads": args.threads,
        "seconds": round(startup, 3),
        "peak_rss_mib": round(peak_rss_mib(), 2),
    }))

    def encode(text, expected_tokens):
        started = time.perf_counter()

        encoded = tokenizer.encode(
            text,
            add_special_tokens=True,
        )

        assert len(encoded.ids) == expected_tokens
        assert encoded.ids[0] == 0
        assert encoded.ids[-1] == 2

        inputs = {
            "input_ids": np.asarray(
                [encoded.ids], dtype=np.int64
            ),
            "attention_mask": np.asarray(
                [encoded.attention_mask], dtype=np.int64
            ),
        }

        output = session.run(
            ["sentence_embedding"],
            inputs,
        )[0]

        assert output.shape == (1, VECTOR_SIZE)
        assert np.isfinite(output).all()

        vector = output[0]

        norm = float(np.linalg.norm(vector))

        assert np.isfinite(norm) and norm > 0

        vector = vector / norm

        assert np.isclose(
            np.linalg.norm(vector), 1.0, atol=1e-5
        )

        return (
            time.perf_counter() - started
        ) * 1000

    completed = 0

    for length in (32, 128, 256, 512):

        tokenizer.enable_truncation(
            max_length=length,
            direction="right",
        )

        for language, sample in SAMPLES.items():

            text = sample * length

            encode(text, length)

            timings = [
                encode(text, length)
                for _ in range(args.runs)
            ]

            completed += len(timings)

            print(json.dumps({
                "language": language,
                "threads": args.threads,
                "tokens": length,
                "runs": len(timings),
                "mean_ms": round(
                    float(np.mean(timings)), 3
                ),
                "p50_ms": round(
                    float(np.percentile(timings, 50)), 3
                ),
                "p95_ms": round(
                    float(np.percentile(timings, 95)), 3
                ),
                "max_ms": round(max(timings), 3),
                "peak_rss_mib": round(
                    peak_rss_mib(), 2
                ),
            }), flush=True)

    print(json.dumps({
        "event": "summary",
        "threads": args.threads,
        "measured_inferences": completed,
        "peak_rss_mib": round(peak_rss_mib(), 2),
    }))

    for name in (
        "memory.current",
        "memory.peak",
        "memory.max",
        "memory.events",
        "cpu.stat",
    ):
        path = Path("/sys/fs/cgroup") / name

        if path.is_file():
            print(name)
            print(path.read_text().strip())

    print("PASS: CPU benchmark completed")


if __name__ == "__main__":
    main()
