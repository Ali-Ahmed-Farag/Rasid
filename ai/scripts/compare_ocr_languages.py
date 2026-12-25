"""Compare isolated OCR language models in an isolated evaluation container."""

import asyncio
import json
import os
import shutil
import sys
from pathlib import Path

import evaluate_ocr_quality as evaluator
import rasid_ai

CONFIGS = (
    ("arabic_only", "ara", 3),
    ("english_only", "eng", 3),
)


def main():
    assert Path("/.dockerenv").exists()

    package = Path(rasid_ai.__file__).parent
    target = Path("/tmp/ocr-experiment/rasid_ai")

    shutil.copytree(package, target)

    worker = target / "ocr_worker.py"
    original = worker.read_text()

    old = '"-l", "eng+ara", "--oem", "1", "--psm", "3"'

    assert original.count(old) == 1

    os.environ["PYTHONPATH"] = str(target.parent)

    for name, languages, psm in CONFIGS:
        replacement = (
            f'"-l", "{languages}", "--oem", "1", '
            f'"--psm", "{psm}"'
        )

        worker.write_text(original.replace(old, replacement))

        print(
            "CONFIG:",
            json.dumps({
                "name": name,
                "languages": languages,
                "psm": psm,
            }),
            flush=True,
        )

        asyncio.run(evaluator.main())

    print("PASS: All OCR configuration experiments completed")


if __name__ == "__main__":
    main()
