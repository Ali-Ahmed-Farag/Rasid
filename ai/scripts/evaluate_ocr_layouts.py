"""Evaluate local OCR against synthetic multilingual fixtures."""

import asyncio
import json
import time
import unicodedata
from collections import defaultdict
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from rasid_ai.image_validation import ImageLimits
from rasid_ai.ocr_adapter import extract_ocr_text


def normalize(text):
    text = unicodedata.normalize("NFC", text)
    text = text.replace("\u200e", "").replace("\u200f", "")
    return " ".join(text.split())


def distance(reference, predicted):
    previous = list(range(len(predicted) + 1))

    for i, left in enumerate(reference, 1):
        current = [i]

        for j, right in enumerate(predicted, 1):
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (left != right),
            ))

        previous = current

    return previous[-1]


def render(case):
    variant = case["variant"]
    size = 26 if variant == "small_font" else 42
    color = 150 if variant == "low_contrast" else 0

    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        size,
    )

    rtl = case["direction"] == "rtl"
    anchor = "ra" if rtl else "la"
    align = "right" if rtl else "left"
    position = (960 if rtl else 40, 65)

    with Image.new("RGB", (1000, 360), "white") as image:
        draw = ImageDraw.Draw(image)

        draw.rectangle(
            (12, 12, 988, 348),
            outline=(210, 210, 210),
            width=2,
        )

        options = {
            "font": font,
            "direction": case["direction"],
            "anchor": anchor,
            "align": align,
            "spacing": 20,
        }

        box = draw.multiline_textbbox(
            position, case["text"], **options
        )

        assert box[0] >= 0 and box[1] >= 0
        assert box[2] <= 1000 and box[3] <= 360

        draw.multiline_text(
            position,
            case["text"],
            fill=(color, color, color),
            **options,
        )

        with BytesIO() as buffer:
            if variant == "jpeg_compressed":
                image.save(buffer, format="JPEG", quality=25)
                return buffer.getvalue(), "image/jpeg"

            image.save(buffer, format="PNG")
            return buffer.getvalue(), "image/png"


def summarize(rows):
    count = len(rows)

    return {
        "cases": count,
        "errors": sum(r["error"] is not None for r in rows),
        "cer": round(
            sum(r["char_errors"] for r in rows)
            / sum(r["reference_chars"] for r in rows), 6
        ),
        "wer": round(
            sum(r["word_errors"] for r in rows)
            / sum(r["reference_words"] for r in rows), 6
        ),
        "exact_matches": sum(r["exact_match"] for r in rows),
        "empty_outputs": sum(r["empty"] for r in rows),
        "mean_latency_ms": round(
            sum(r["latency_ms"] for r in rows) / count, 2
        ),
        "max_latency_ms": max(r["latency_ms"] for r in rows),
    }


async def main():
    dataset = json.loads(Path("/cases.json").read_text())
    rows = []
    groups = defaultdict(list)
    variants = defaultdict(list)

    assert distance("abc", "abc") == 0
    assert distance("abc", "") == 3
    assert distance("abc", "adc") == 1

    for case in dataset["cases"]:
        data, media_type = render(case)
        reference = normalize(case["text"])
        error = None
        started = time.perf_counter()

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
            "reference": reference,
            "predicted": predicted,
            "char_errors": distance(reference, predicted),
            "word_errors": distance(
                reference.split(), predicted.split()
            ),
            "reference_chars": len(reference),
            "reference_words": len(reference.split()),
            "exact_match": reference == predicted,
            "empty": not predicted,
            "error": error,
            "latency_ms": round(
                (time.perf_counter() - started) * 1000, 2
            ),
        }

        rows.append(row)
        groups[case["language"]].append(row)
        variants[case["variant"]].append(row)

        print(json.dumps(row, ensure_ascii=False), flush=True)

    report = {
        "dataset_version": dataset["version"],
        "overall": summarize(rows),
        "by_language": {
            key: summarize(value)
            for key, value in groups.items()
        },
        "by_variant": {
            key: summarize(value)
            for key, value in variants.items()
        },
    }

    print("SUMMARY:", json.dumps(report), flush=True)

    assert len(rows) == 80
    assert report["overall"]["errors"] == 0

    print("PASS: Layout evaluation completed")


if __name__ == "__main__":
    asyncio.run(main())
