"""Compare fixed OCR configurations in an isolated evaluation container."""

import asyncio
import json
import os
import shutil
import sys
from pathlib import Path

import evaluate_ocr_quality as evaluator
import rasid_ai

CONFIGS = (
    ("baseline", "eng+ara", 3),
    ("ara_psm3", "ara+eng", 3),
    ("eng_psm6", "eng+ara", 6),
    ("ara_psm6", "ara+eng", 6),
    ("eng_psm11", "eng+ara", 11),
    ("ara_psm11", "ara+eng", 11),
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
