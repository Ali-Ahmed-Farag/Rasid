"""Evaluate an experimental empty-output OCR fallback."""

import asyncio
import json
import os
import random
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

import rasid_ai
import evaluate_ocr_quality as evaluator
import evaluate_ocr_layouts as layouts

from rasid_ai.image_validation import ImageLimits
from rasid_ai.ocr_adapter import extract_ocr_text


LIMITS = ImageLimits(10485760, 4096, 16000000)

DATASETS = (
    ("development", "cases.json", evaluator.render),
    ("validation", "validation-cases.json", evaluator.render),
    ("layout", "layout-cases.json", layouts.render),
)


def prepare_worker():
    assert Path("/.dockerenv").exists()

    package = Path(rasid_ai.__file__).parent
    target = Path("/tmp/ocr-fallback/rasid_ai")

    shutil.copytree(package, target)

    worker = target / "ocr_worker.py"
    original = worker.read_text()

    old = '"-l", "eng+ara", "--oem", "1", "--psm", "3"'

    assert original.count(old) == 1

    os.environ["PYTHONPATH"] = str(target.parent)
    os.chdir(target.parent)

    assert Path.cwd() == target.parent

    return worker, original, old


def verify_worker(worker, expected_psm):
    probe = (
        "from pathlib import Path; "
        "import rasid_ai.ocr_worker as worker; "
        "print(Path(worker.__file__).resolve())"
    )

    actual = subprocess.check_output(
        [sys.executable, "-B", "-c", probe],
        text=True,
    ).strip()

    assert Path(actual) == worker.resolve(), actual

    source = worker.read_text()
    expected = f'"--psm", "{expected_psm}"'
    assert expected in source

    print(
        f"VERIFIED_WORKER: {actual} PSM={expected_psm}",
        flush=True,
    )


async def recognize(data, media_type):
    started = time.perf_counter()

    try:
        output = await extract_ocr_text(
            data,
            media_type=media_type,
            limits=LIMITS,
            memory_bytes=512 * 1024 * 1024,
            cpu_seconds=10,
            timeout_seconds=15,
            max_output_bytes=262144,
        )

        return {
            "text": evaluator.normalize(output),
            "error": None,
            "latency_ms": round(
                (time.perf_counter() - started) * 1000, 2
            ),
        }

    except Exception as exc:
        return {
            "text": "",
            "error": type(exc).__name__,
            "latency_ms": round(
                (time.perf_counter() - started) * 1000, 2
            ),
        }


def blank_cases():
    rng = random.Random(42)

    for index in range(20):
        variant = index % 4

        with Image.new(
            "RGB", (1000, 300), "white"
        ) as image:

            draw = ImageDraw.Draw(image)

            if variant == 1:
                draw.rectangle(
                    (30, 30, 970, 270),
                    outline="black",
                    width=3,
                )

            elif variant == 2:
                for _ in range(15):
                    x = rng.randint(20, 950)
                    y = rng.randint(20, 250)

                    draw.ellipse(
                        (x, y, x + 15, y + 15),
                        fill="gray",
                    )

            elif variant == 3:
                for x in range(100, 900, 100):
                    draw.line(
                        (x, 40, x, 260),
                        fill="gray",
                        width=2,
                    )

            with BytesIO() as buffer:
                image.save(buffer, format="PNG")

                yield (
                    {
                        "id": f"blank-{index + 1:02d}",
                        "language": "no_text",
                        "variant": str(variant),
                        "text": "",
                    },
                    buffer.getvalue(),
                    "image/png",
                )


async def evaluate(
    case, data, media_type,
    dataset, worker, original, old
):
    worker.write_text(original)
    verify_worker(worker, 3)

    baseline = await recognize(data, media_type)

    fallback = None

    if baseline["error"] is None and not baseline["text"]:
        replacement = (
            '"-l", "eng+ara", "--oem", "1", "--psm", "11"'
        )

        worker.write_text(
            original.replace(old, replacement)
        )

        verify_worker(worker, 11)
        fallback = await recognize(data, media_type)

    final = (
        fallback["text"]
        if fallback and fallback["error"] is None
        else baseline["text"]
    )

    reference = evaluator.normalize(case["text"])

    row = {
        "dataset": dataset,
        "id": case["id"],
        "language": case["language"],
        "variant": case["variant"],
        "reference": reference,
        "baseline": baseline,
        "fallback": fallback,
        "final": final,
        "fallback_attempted": fallback is not None,
        "recovered": bool(
            fallback and not fallback["error"] and final
        ),
        "baseline_exact": baseline["text"] == reference,
        "final_exact": final == reference,
        "baseline_char_errors": evaluator.distance(
            reference, baseline["text"]
        ),
        "final_char_errors": evaluator.distance(
            reference, final
        ),
        "baseline_word_errors": evaluator.distance(
            reference.split(), baseline["text"].split()
        ),
        "final_word_errors": evaluator.distance(
            reference.split(), final.split()
        ),
        "total_latency_ms": round(
            baseline["latency_ms"]
            + (fallback["latency_ms"] if fallback else 0),
            2,
        ),
    }

    print(json.dumps(row, ensure_ascii=False), flush=True)

    return row


def summarize(rows):
    chars = sum(len(r["reference"]) for r in rows)

    words = sum(
        len(r["reference"].split()) for r in rows
    )

    attempted = [
        r for r in rows if r["fallback_attempted"]
    ]

    return {
        "cases": len(rows),
        "fallback_attempts": len(attempted),
        "recovered_outputs": sum(
            r["recovered"] for r in rows
        ),
        "recovered_exact": sum(
            r["recovered"] and r["final_exact"]
            for r in rows
        ),
        "baseline_empty": sum(
            not r["baseline"]["text"] for r in rows
        ),
        "final_empty": sum(
            not r["final"] for r in rows
        ),
        "baseline_exact": sum(
            r["baseline_exact"] for r in rows
        ),
        "final_exact": sum(
            r["final_exact"] for r in rows
        ),
        "baseline_cer": round(
            sum(r["baseline_char_errors"] for r in rows)
            / chars, 6
        ) if chars else None,
        "final_cer": round(
            sum(r["final_char_errors"] for r in rows)
            / chars, 6
        ) if chars else None,
        "baseline_wer": round(
            sum(r["baseline_word_errors"] for r in rows)
            / words, 6
        ) if words else None,
        "final_wer": round(
            sum(r["final_word_errors"] for r in rows)
            / words, 6
        ) if words else None,
        "baseline_errors": sum(
            r["baseline"]["error"] is not None
            for r in rows
        ),
        "fallback_errors": sum(
            r["fallback"]["error"] is not None
            for r in attempted
        ),
        "mean_baseline_ms": round(
            sum(r["baseline"]["latency_ms"] for r in rows)
            / len(rows), 2
        ),
        "mean_total_ms": round(
            sum(r["total_latency_ms"] for r in rows)
            / len(rows), 2
        ),
        "mean_fallback_ms": round(
            sum(r["fallback"]["latency_ms"] for r in attempted)
            / len(attempted), 2
        ) if attempted else None,
        "max_total_ms": max(
            r["total_latency_ms"] for r in rows
        ),
    }


async def main():
    worker, original, old = prepare_worker()

    rows = []
    blank_rows = []
    groups = defaultdict(list)
    datasets = defaultdict(list)

    try:
        for name, filename, render in DATASETS:
            dataset = json.loads(
                (Path("/evaluation") / filename).read_text()
            )

            assert len(dataset["cases"]) == 80

            for case in dataset["cases"]:
                data, media_type = render(case)

                row = await evaluate(
                    case, data, media_type, name,
                    worker, original, old,
                )

                rows.append(row)
                groups[case["language"]].append(row)
                datasets[name].append(row)

        for case, data, media_type in blank_cases():
            blank_rows.append(await evaluate(
                case, data, media_type, "no_text",
                worker, original, old,
            ))

    finally:
        worker.write_text(original)

    report = {
        "overall": summarize(rows),
        "by_language": {
            key: summarize(value)
            for key, value in groups.items()
        },
        "by_dataset": {
            key: summarize(value)
            for key, value in datasets.items()
        },
        "no_text": summarize(blank_rows),
        "no_text_baseline_false_readings": sum(
            bool(r["baseline"]["text"])
            for r in blank_rows
        ),
        "no_text_final_false_readings": sum(
            bool(r["final"])
            for r in blank_rows
        ),
    }

    print("SUMMARY:", json.dumps(report), flush=True)

    assert len(rows) == 240
    assert len(blank_rows) == 20

    for row in rows + blank_rows:
        assert row["baseline"]["error"] is None

        if row["fallback"]:
            assert row["fallback"]["error"] is None

        if row["baseline"]["text"]:
            assert not row["fallback_attempted"]
            assert row["final"] == row["baseline"]["text"]

    print("PASS: OCR fallback experiment completed")


if __name__ == "__main__":
    asyncio.run(main())
