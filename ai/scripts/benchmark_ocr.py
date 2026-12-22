"""Reproducible offline OCR benchmark using synthetic images."""

import asyncio
import math
import statistics
import time
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from rasid_ai.image_validation import ImageLimits
from rasid_ai.ocr_adapter import extract_ocr_text


def edit_distance(reference, predicted):
    previous = list(range(len(predicted) + 1))

    for i, expected in enumerate(reference, 1):
        current = [i]
        for j, actual in enumerate(predicted, 1):
            current.append(min(
                previous[j] + 1,
                current[j - 1] + 1,
                previous[j - 1] + (expected != actual),
            ))
        previous = current

    return previous[-1]


def normalize_for_metrics(text):
    return " ".join(
        text.replace("\u200e", "").replace("\u200f", "").split()
    )


SAMPLES = {
    "english": (
        "Verify your message",
        "Protect your account",
        "Never share your password",
        "Check the source before sharing",
    ),
    "arabic": (
        "اختبار قراءة النص العربي",
        "تحقق من صحة الرسالة",
        "لا تشارك كلمة المرور",
        "تأكد من المصدر قبل النشر",
    ),
    "mixed": (
        "Rasid اختبار",
        "Security حماية",
        "تحقق من Email",
        "Account حماية الحساب",
    ),
}


def render_sample(text, language, font_size=48, image_format="PNG"):
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size
    )
    direction = "rtl" if language == "arabic" else "ltr"

    with Image.new("RGB", (1600, 300), "white") as image:
        ImageDraw.Draw(image).text(
            (40, 45), text, font=font,
            fill="black", direction=direction,
        )
        with BytesIO() as buffer:
            image.save(buffer, format=image_format)
            return buffer.getvalue()


async def benchmark():
    for size, fmt in ((48, "PNG"), (24, "PNG"),
                      (48, "JPEG"), (48, "WEBP")):
        print(f"\n=== Format: {fmt} | Font: {size}px ===")
        await benchmark_profile(size, fmt)


async def benchmark_profile(size, fmt):
    for language, samples in SAMPLES.items():
        char_errors = word_errors = 0
        char_total = word_total = 0
        latencies = []
        exact = 0

        for reference in samples:
            data = render_sample(reference, language, size, fmt)
            started = time.perf_counter()

            predicted = await extract_ocr_text(
                data, media_type=f"image/{fmt.lower()}",
                limits=ImageLimits(10485760, 4096, 16000000),
                memory_bytes=512 * 1024 * 1024,
                cpu_seconds=10,
                timeout_seconds=15,
                max_output_bytes=262144,
            )

            latencies.append(time.perf_counter() - started)
            ref = normalize_for_metrics(reference)
            pred = normalize_for_metrics(predicted)

            if ref != pred:
                print(f"Expected: {ref!r}")
                print(f"Predicted: {pred!r}")
            exact += int(ref == pred)
            char_errors += edit_distance(ref, pred)
            word_errors += edit_distance(ref.split(), pred.split())
            char_total += len(ref)
            word_total += len(ref.split())

        p95 = sorted(latencies)[math.ceil(len(latencies) * 0.95) - 1]

        print(f"\nLanguage: {language}")
        print(f"Samples: {len(samples)}")
        print(f"Exact matches: {exact}/{len(samples)}")
        print(f"CER: {100 * char_errors / char_total:.2f}%")
        print(f"WER: {100 * word_errors / word_total:.2f}%")
        print(f"Median latency: {statistics.median(latencies):.3f}s")
        print(f"P95 latency: {p95:.3f}s")


if __name__ == "__main__":
    asyncio.run(benchmark())
