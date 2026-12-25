"""Measure concurrent local embedding and OCR resource usage."""

import asyncio
import json
import math
import time
from io import BytesIO
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from rasid_ai.image_validation import ImageLimits
from rasid_ai.ocr_adapter import extract_ocr_text
from rasid_ai.runtime import create_offline_runtime_app


SAMPLES = (
    ("english", "Rasid local OCR test", "ltr"),
    ("arabic", "اختبار قراءة النص العربي", "rtl"),
    ("egyptian", "اتأكد من الرسالة قبل ما تفتح الرابط", "rtl"),
    ("mixed", "Rasid اختبار", "ltr"),
)


def cgroup(name):
    return Path("/sys/fs/cgroup", name).read_text().strip()


def memory_mib(name):
    return round(int(cgroup(name)) / 1048576, 2)


def make_image(text, direction):
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        48,
    )

    with Image.new("RGB", (1200, 300), "white") as image:
        ImageDraw.Draw(image).text(
            (40, 45),
            text,
            font=font,
            fill="black",
            direction=direction,
        )

        with BytesIO() as buffer:
            image.save(buffer, format="PNG")
            return buffer.getvalue()


def normalize(text):
    return " ".join(
        text.replace("\u200e", "")
        .replace("\u200f", "")
        .split()
    )


async def run_pair(models, sample, workload):
    language, text, direction = sample

    embedding_text = (
        text if workload == "short"
        else " ".join([text] * 180)
    )

    data = make_image(text, direction)
    started = time.perf_counter()

    async def embedding():
        begin = time.perf_counter()

        vector = await asyncio.to_thread(
            models.embedding.encode,
            embedding_text,
        )

        assert len(vector) == 1024
        assert all(math.isfinite(x) for x in vector)

        norm = math.sqrt(sum(x * x for x in vector))
        assert abs(norm - 1.0) < 0.0001

        return round(
            (time.perf_counter() - begin) * 1000, 2
        )

    async def ocr():
        begin = time.perf_counter()

        result = await extract_ocr_text(
            data,
            media_type="image/png",
            limits=ImageLimits(
                max_bytes=10485760,
                max_side=4096,
                max_pixels=16000000,
            ),
            memory_bytes=512 * 1024 * 1024,
            cpu_seconds=10,
            timeout_seconds=15,
            max_output_bytes=262144,
        )

        assert result.strip(), f"Empty OCR output: {language}/{workload}"

        return {
            "latency_ms": round(
                (time.perf_counter() - begin) * 1000, 2
            ),
            "exact_match": normalize(result) == normalize(text),
        }

    embedding_ms, ocr_result = await asyncio.gather(
        embedding(), ocr()
    )

    return {
        "language": language,
        "workload": workload,
        "input_characters": len(embedding_text),
        "embedding_ms": embedding_ms,
        "ocr_ms": ocr_result["latency_ms"],
        "ocr_exact_match": ocr_result["exact_match"],
        "combined_ms": round(
            (time.perf_counter() - started) * 1000, 2
        ),
        "memory_current_mib": memory_mib("memory.current"),
        "memory_peak_mib": memory_mib("memory.peak"),
    }


def main():
    initial_events = dict(
        line.split()
        for line in cgroup("memory.events").splitlines()
    )

    assert int(cgroup("memory.max")) == 3 * 1024**3

    started = time.perf_counter()
    app = create_offline_runtime_app()
    results = []

    with TestClient(app) as client:
        startup_seconds = round(
            time.perf_counter() - started, 3
        )

        health = client.get("/v1/health")
        assert health.status_code == 200
        assert health.json()["activeModel"] == "bge-m3"
        assert health.json()["status"] == "degraded"

        print("HEALTH:", health.json(), flush=True)
        print("STARTUP_SECONDS:", startup_seconds, flush=True)
        print(
            "STARTUP_PEAK_MIB:",
            memory_mib("memory.peak"),
            flush=True,
        )

        models = app.state.initialized_models

        for workload in ("short", "long"):
            for iteration in range(3):
                for sample in SAMPLES:
                    result = asyncio.run(
                        run_pair(models, sample, workload)
                    )

                    result["iteration"] = iteration + 1
                    results.append(result)

                    print(json.dumps(result), flush=True)

        assert client.get("/v1/health").status_code == 200

    assert app.state.initialized_models is None

    events = dict(
        line.split()
        for line in cgroup("memory.events").splitlines()
    )

    peak = int(cgroup("memory.peak"))
    limit = int(cgroup("memory.max"))

    summary = {
        "completed_pairs": len(results),
        "short_pairs": 12,
        "long_pairs": 12,
        "startup_seconds": startup_seconds,
        "memory_limit_mib": limit / 1048576,
        "peak_memory_mib": round(peak / 1048576, 2),
        "headroom_mib": round(
            (limit - peak) / 1048576, 2
        ),
        "peak_memory_percent": round(
            peak / limit * 100, 2
        ),
        "max_embedding_ms": max(
            x["embedding_ms"] for x in results
        ),
        "max_ocr_ms": max(
            x["ocr_ms"] for x in results
        ),
        "max_combined_ms": max(
            x["combined_ms"] for x in results
        ),
        "ocr_exact_matches": sum(
            x["ocr_exact_match"] for x in results
        ),
        "memory_events": events,
    }

    print("SUMMARY:", json.dumps(summary), flush=True)

    assert len(results) == 24
    assert peak < limit

    for event in ("oom", "oom_kill"):
        assert int(events[event]) == int(initial_events[event])

    print(
        "PASS: Combined inference and OCR benchmark",
        flush=True,
    )


if __name__ == "__main__":
    main()
