"""Evaluate fixed local OCR on synthetic mobile-message simulations."""

import asyncio
import json
import random
import re
import time
from collections import defaultdict
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from rasid_ai.image_validation import ImageLimits
from rasid_ai.ocr_adapter import extract_ocr_text
from rasid_ai.unicode_privacy import BLOCKED_MARKS

from evaluate_ocr_quality import normalize, distance


FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def render(case):
    variant = case["variant"]
    dark = variant == "chat_dark"
    background = (28, 30, 34) if dark else (232, 235, 239)
    panel = (53, 57, 64) if dark else (255, 255, 255)
    ink = (240, 240, 240) if dark else (25, 25, 25)

    with Image.new("RGB", (1080, 440), background) as image:
        draw = ImageDraw.Draw(image)

        if not case["text"]:
            rng = random.Random(case["seed"])

            for _ in range(12):
                x = rng.randint(20, 850)
                y = rng.randint(20, 320)
                w = rng.randint(20, 150)
                h = rng.randint(20, 90)
                color = tuple(
                    rng.randint(90, 220) for _ in range(3)
                )

                if variant == "negative_0":
                    draw.rectangle(
                        (x, y, x + w, y + h), fill=color
                    )
                elif variant == "negative_1":
                    draw.ellipse(
                        (x, y, x + w, y + h), fill=color
                    )
                elif variant == "negative_2":
                    draw.line(
                        (x, y, x + w, y + h),
                        fill=color, width=5,
                    )

        else:
            draw.rounded_rectangle(
                (35, 40, 1045, 400),
                radius=25,
                fill=panel,
            )

            size = (
                27 if variant == "notification_small" else 40
            )

            font = ImageFont.truetype(FONT, size)
            rtl = case["direction"] == "rtl"
            x = 1000 if rtl else 80
            anchor = "ra" if rtl else "la"

            for index, line in enumerate(
                case["text"].splitlines()
            ):
                y = 100 + index * 85

                box = draw.textbbox(
                    (x, y),
                    line,
                    font=font,
                    anchor=anchor,
                    direction=case["direction"],
                )

                assert box[0] >= 35
                assert box[2] <= 1045
                assert box[1] >= 40
                assert box[3] <= 400

                draw.text(
                    (x, y),
                    line,
                    font=font,
                    anchor=anchor,
                    direction=case["direction"],
                    fill=ink,
                )

        with BytesIO() as buffer:
            if variant == "compressed_chat":
                image.save(buffer, format="JPEG", quality=20)
                return buffer.getvalue(), "image/jpeg"

            image.save(buffer, format="PNG")
            return buffer.getvalue(), "image/png"


def numbers(text):
    return re.findall(r"[0-9]+", text)


def urls(text):
    return re.findall(r"https?://[^\s]+", text)


def summarize(rows):
    chars = sum(r["reference_chars"] for r in rows)
    words = sum(r["reference_words"] for r in rows)

    numeric = [r for r in rows if r["has_numbers"]]
    links = [r for r in rows if r["has_urls"]]

    return {
        "cases": len(rows),
        "errors": sum(r["error"] is not None for r in rows),
        "cer": (
            round(sum(r["char_errors"] for r in rows) / chars, 6)
            if chars else None
        ),
        "wer": (
            round(sum(r["word_errors"] for r in rows) / words, 6)
            if words else None
        ),
        "exact_matches": sum(r["exact_match"] for r in rows),
        "empty_outputs": sum(r["empty"] for r in rows),
        "false_empty_outputs": sum(
            r["reference_chars"] > 0
            and r["empty"]
            and r["error"] is None
            for r in rows
        ),
        "false_readings": sum(
            r["reference_chars"] == 0 and not r["empty"]
            for r in rows
        ),
        "numeric_cases": len(numeric),
        "numeric_exact": sum(r["numbers_exact"] for r in numeric),
        "url_cases": len(links),
        "url_exact": sum(r["urls_exact"] for r in links),
        "blocked_mark_outputs": sum(
            r["blocked_marks"] for r in rows
        ),
        "mean_latency_ms": round(
            sum(r["latency_ms"] for r in rows) / len(rows), 2
        ),
        "max_latency_ms": max(r["latency_ms"] for r in rows),
    }


async def main():
    dataset = json.loads(Path("/cases.json").read_text())
    rows = []
    groups = defaultdict(list)
    variants = defaultdict(list)

    assert len(dataset["cases"]) == 100

    for case in dataset["cases"]:
        data, media_type = render(case)
        reference = normalize(case["text"])
        started = time.perf_counter()
        error = None

        try:
            output = await extract_ocr_text(
                data,
                media_type=media_type,
                limits=ImageLimits(10485760, 4096, 16000000),
                memory_bytes=512 * 1024 * 1024,
                cpu_seconds=10,
                timeout_seconds=15,
                max_output_bytes=262144,
            )
        except Exception as exc:
            output = ""
            error = type(exc).__name__

        predicted = normalize(output)

        row = {
            "id": case["id"],
            "language": case["language"],
            "variant": case["variant"],
            "reference_chars": len(reference),
            "reference_words": len(reference.split()),
            "char_errors": distance(reference, predicted),
            "word_errors": distance(
                reference.split(), predicted.split()
            ),
            "exact_match": (
                error is None and reference == predicted
            ),
            "empty": not predicted,
            "has_numbers": bool(numbers(reference)),
            "numbers_exact": (
                error is None
                and numbers(reference) == numbers(predicted)
            ),
            "has_urls": bool(urls(reference)),
            "urls_exact": (
                error is None
                and urls(reference) == urls(predicted)
            ),
            "blocked_marks": any(
                mark in output for mark in BLOCKED_MARKS
            ),
            "error": error,
            "latency_ms": round(
                (time.perf_counter() - started) * 1000, 2
            ),
        }

        rows.append(row)
        groups[case["language"]].append(row)
        variants[case["variant"]].append(row)

        print(json.dumps(row), flush=True)

    report = {
        "dataset_version": dataset["version"],
        "text_cases": summarize([
            r for r in rows if r["reference_chars"]
        ]),
        "negative_controls": summarize(groups["no_text"]),
        "by_language": {
            k: summarize(v) for k, v in groups.items()
        },
        "by_variant": {
            k: summarize(v) for k, v in variants.items()
        },
    }

    print("SUMMARY:", json.dumps(report), flush=True)

    assert len(rows) == 100
    assert all(r["error"] is None for r in rows)

    print("PASS: Representative synthetic evaluation completed")


if __name__ == "__main__":
    asyncio.run(main())
