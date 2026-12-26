"""Diagnose OCR failures using synthetic clean fixtures."""

import json
import subprocess
import time
from collections import defaultdict
from pathlib import Path

from evaluate_ocr_quality import (
    render, normalize, distance, summarize,
)

CONFIGS = {
    "baseline": [],
    "no_inversion": [
        "-c", "tessedit_do_invert=0",
    ],
    "no_dict_correction": [
        "-c", "tessedit_enable_dict_correction=0",
    ],
    "no_dictionaries": [
        "-c", "load_system_dawg=0",
        "-c", "load_freq_dawg=0",
    ],
}


def main():
    dataset = json.loads(Path("/cases.json").read_text())
    cases = [
        c for c in dataset["cases"]
        if c["variant"] == "clean"
    ]

    assert len(cases) == 20

    params = subprocess.check_output(
        ["tesseract", "--print-parameters"],
        text=True,
        timeout=15,
    )

    available = {
        line.split()[0]
        for line in params.splitlines()
        if line.split()
    }

    for name, options in CONFIGS.items():
        for option in options:
            if "=" in option:
                assert option.split("=")[0] in available

        print("CONFIG:", name, flush=True)

        rows = []
        groups = defaultdict(list)

        for case in cases:
            data, _ = render(case)
            started = time.perf_counter()

            result = subprocess.run(
                [
                    "tesseract", "stdin", "stdout",
                    "-l", "eng+ara",
                    "--oem", "1",
                    "--psm", "3",
                    *options,
                ],
                input=data,
                capture_output=True,
                timeout=15,
                check=True,
            )

            reference = normalize(case["text"])
            predicted = normalize(
                result.stdout.decode("utf-8")
            )

            row = {
                "id": case["id"],
                "language": case["language"],
                "reference": reference,
                "predicted": predicted,
                "char_errors": distance(
                    reference, predicted
                ),
                "word_errors": distance(
                    reference.split(), predicted.split()
                ),
                "reference_chars": len(reference),
                "reference_words": len(reference.split()),
                "exact_match": reference == predicted,
                "empty": not predicted,
                "error": None,
                "latency_ms": round(
                    (time.perf_counter() - started) * 1000,
                    2,
                ),
            }

            rows.append(row)
            groups[case["language"]].append(row)

            print(
                json.dumps(row, ensure_ascii=False),
                flush=True,
            )

        print("SUMMARY:", json.dumps({
            "config": name,
            "overall": summarize(rows),
            "by_language": {
                lang: summarize(values)
                for lang, values in groups.items()
            },
        }), flush=True)

    print("PASS: OCR diagnostic experiments completed")


if __name__ == "__main__":
    main()
