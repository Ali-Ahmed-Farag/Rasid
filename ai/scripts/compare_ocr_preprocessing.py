import sys
"""Evaluate bounded preprocessing candidates on synthetic OCR fixtures."""

import asyncio
import json
import os
import shutil
from pathlib import Path

import evaluate_ocr_quality as evaluator
import rasid_ai

CONFIGS = (
    ("autocontrast", 3, """
            image = ImageOps.autocontrast(ImageOps.grayscale(image))
"""),
    ("content_crop", 3, """
            gray = ImageOps.autocontrast(ImageOps.grayscale(image))
            mask = gray.point(lambda p: 255 if p < 180 else 0)
            box = mask.getbbox()
            if box:
                image = ImageOps.expand(
                    gray.crop(box), border=20, fill=255
                )
"""),
    ("crop_upscale", 3, """
            gray = ImageOps.autocontrast(ImageOps.grayscale(image))
            mask = gray.point(lambda p: 255 if p < 180 else 0)
            box = mask.getbbox()
            if box:
                cropped = gray.crop(box)
                width, height = cropped.size
                if (
                    max(width, height) * 2 <= 4000
                    and width * height * 4 <= 15000000
                ):
                    cropped = cropped.resize(
                        (width * 2, height * 2),
                        Image.Resampling.LANCZOS,
                    )
                image = ImageOps.expand(
                    cropped, border=20, fill=255
                )
"""),
    ("single_line_psm7", 7, ""),
)


def main():
    assert Path("/.dockerenv").exists()

    package = Path(rasid_ai.__file__).parent
    target = Path("/tmp/ocr-experiment/rasid_ai")

    shutil.copytree(package, target)

    worker = target / "ocr_worker.py"
    original = worker.read_text()

    marker = '            image.save(buffer, format="PNG")'
    assert original.count(marker) == 1
    assert original.count('"--psm", "3"') == 1

    os.environ["PYTHONPATH"] = str(target.parent)
    os.chdir(target.parent)

    import subprocess

    actual_worker = subprocess.check_output(
        [
            sys.executable, "-B", "-c",
            "import rasid_ai.ocr_worker as w; print(w.__file__)",
        ],
        text=True,
    ).strip()

    assert Path(actual_worker).resolve() == (
        target / "ocr_worker.py"
    ).resolve()

    print("VERIFIED_WORKER:", actual_worker, flush=True)

    os.chdir(target.parent)

    import subprocess

    actual_worker = subprocess.check_output(
        [
            sys.executable, "-B", "-c",
            "import rasid_ai.ocr_worker as w; print(w.__file__)",
        ],
        text=True,
    ).strip()

    assert Path(actual_worker).resolve() == (
        target / "ocr_worker.py"
    ).resolve()

    print("VERIFIED_WORKER:", actual_worker, flush=True)


    for name, psm, preprocessing in CONFIGS:
        source = original.replace(
            "from io import BytesIO",
            "from io import BytesIO\nfrom PIL import Image, ImageOps",
        )

        source = source.replace(
            '"--psm", "3"',
            f'"--psm", "{psm}"',
        )

        source = source.replace(
            marker, preprocessing + marker
        )

        compile(source, str(worker), "exec")
        worker.write_text(source)

        print(
            "CONFIG:",
            json.dumps({
                "name": name,
                "languages": "eng+ara",
                "psm": psm,
            }),
            flush=True,
        )

        asyncio.run(evaluator.main())

    print("PASS: Preprocessing experiments completed")


if __name__ == "__main__":
    main()
