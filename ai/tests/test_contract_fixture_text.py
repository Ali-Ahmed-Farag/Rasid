"""Pin the example copy separately from the general response schema."""

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CURRENT = ROOT / "stub-responses"
DRAFT = ROOT / "drafts" / "1.1.0-draft" / "stub-responses"

# Match both languages by scenario so a swap between verdicts fails too.
SUMMARIES = {
    "safe": (
        "مفيش علامات خطر واضحة في المثال ده، بس ده مش ضمان للأمان.",
        "No clear risk indicators in this example. This is not a guarantee.",
    ),
    "suspicious": (
        "فيه علامات مريبة في المثال ده. اتأكد من المصدر قبل ما تتصرف.",
        "This example has suspicious indicators. Verify the source.",
    ),
    "dangerous": (
        "فيه علامات نصب في المثال ده. ما تشاركش بياناتك.",
        "This example has scam indicators. Do not share your details.",
    ),
    "unsure": (
        "الأدلة في المثال ده مش كفاية عشان نحكم.",
        "There is not enough evidence in this example to decide.",
    ),
    "failed-agent": (
        "جزء من الفحص ما اكتملش، والأدلة المتاحة مش كفاية عشان نحكم.",
        "Part of the analysis was unavailable in this example. "
        "There is not enough evidence to decide.",
    ),
    "empty-ocr": (
        "ما قدرناش نقرأ نص واضح في الصورة. جرّب صورة أوضح.",
        "No clear text was found in the image. Try a clearer image.",
    ),
}


def read_summary(directory, name):
    path = directory / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))["summary"]


class ContractFixtureTextTests(unittest.TestCase):
    def test_current_summaries_match_the_arabic_examples(self):
        for name, (arabic, _) in SUMMARIES.items():
            with self.subTest(name=name):
                summary = read_summary(CURRENT, name)
                self.assertEqual(summary, arabic)
                # The escaped range survives even if both copies lose Arabic.
                self.assertRegex(summary, r"[\u0621-\u064a]")

    def test_draft_summaries_keep_both_languages(self):
        for name, (arabic, english) in SUMMARIES.items():
            with self.subTest(name=name):
                summary = read_summary(DRAFT, name)
                self.assertEqual(summary, {"ar": arabic, "en": english})
                self.assertRegex(summary["ar"], r"[\u0621-\u064a]")


if __name__ == "__main__":
    unittest.main(verbosity=2)
