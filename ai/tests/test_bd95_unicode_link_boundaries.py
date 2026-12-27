"""Verify the exact BD-95 trailing URL mark policy."""

import unittest

from pii.normalize import INVISIBLE_MARK_CHARS
from rasid_ai.errors import ServiceError
from rasid_ai.message_links import extract_message_links
from rasid_ai.unicode_privacy import (
    BLOCKED_MARKS,
    reject_invisible_marks,
)


URL = "https://example.com/verify"

PREFIXES = (
    "Check this link ",
    "تحقق من الرابط ",
    "بص على اللينك ده ",
    "راجع الرابط Verify ",
)

EXPECTED_CODE_POINTS = {
    0x00AD, 0x061C,
    *range(0x200B, 0x2010),
    *range(0x202A, 0x202F),
    *range(0x2060, 0x2065),
    *range(0x2066, 0x206A),
    0xFEFF,
}


class BD95UnicodeLinkBoundaryTests(unittest.TestCase):

    def test_exact_shared_mark_set(self):
        self.assertEqual(len(BLOCKED_MARKS), 22)
        self.assertEqual(
            {ord(mark) for mark in BLOCKED_MARKS},
            EXPECTED_CODE_POINTS,
        )
        self.assertEqual(
            BLOCKED_MARKS,
            INVISIBLE_MARK_CHARS,
        )

    def test_all_trailing_marks_multilingual(self):
        for prefix in PREFIXES:
            for mark in sorted(BLOCKED_MARKS):
                for trailing in (mark, mark * 2):
                    for suffix in ("", " Follow up"):
                        with self.subTest(
                            prefix=prefix,
                            mark=hex(ord(mark)),
                            count=len(trailing),
                            suffix=bool(suffix),
                        ):
                            links = extract_message_links(
                                prefix + URL + trailing + suffix
                            )
                            self.assertEqual(links, [URL])
                            reject_invisible_marks(links[0])

    def test_all_marks_before_and_after_url(self):
        for prefix in PREFIXES:
            for mark in sorted(BLOCKED_MARKS):
                with self.subTest(
                    prefix=prefix,
                    mark=hex(ord(mark)),
                ):
                    self.assertEqual(
                        extract_message_links(
                            prefix + mark + URL + mark
                        ),
                        [URL],
                    )

    def test_mixed_trailing_mark_sequences(self):
        trailing = "".join(sorted(BLOCKED_MARKS))

        for prefix in PREFIXES:
            for sequence in (trailing, trailing[::-1]):
                with self.subTest(prefix=prefix):
                    self.assertEqual(
                        extract_message_links(
                            prefix + URL + sequence
                        ),
                        [URL],
                    )

    def test_all_internal_marks_remain_blocked(self):
        for prefix in PREFIXES:
            for mark in sorted(BLOCKED_MARKS):
                for url in (
                    f"https://exam{mark}ple.com/verify",
                    f"https://example.com/ver{mark}ify",
                    f"{URL}?ref=ab{mark}cd",
                ):
                    with self.subTest(
                        prefix=prefix,
                        mark=hex(ord(mark)),
                        url=ascii(url),
                    ):
                        links = extract_message_links(
                            prefix + url + mark
                        )

                        self.assertEqual(links, [url])

                        with self.assertRaises(ServiceError) as caught:
                            reject_invisible_marks(links[0])

                        self.assertEqual(
                            caught.exception.code,
                            "pii_scrub_failed",
                        )

    def test_direct_marked_urls_remain_blocked(self):
        for mark in sorted(BLOCKED_MARKS):
            for url in (
                mark + URL,
                URL + mark,
                mark + URL + mark,
            ):
                with self.subTest(
                    mark=hex(ord(mark)),
                    url=ascii(url),
                ):
                    with self.assertRaises(ServiceError) as caught:
                        reject_invisible_marks(url)

                    self.assertEqual(
                        caught.exception.code,
                        "pii_scrub_failed",
                    )

    def test_explicit_backend_requested_marks(self):
        for mark in ("\u200e", "\u2069"):
            self.assertEqual(
                extract_message_links(URL + mark),
                [URL],
            )

    def test_clean_urls_unchanged(self):
        for url in (
            URL,
            URL + "?ref=abc",
            URL + "/",
            URL + "?ref=123",
        ):
            self.assertEqual(
                extract_message_links(url),
                [url],
            )


if __name__ == "__main__":
    unittest.main()
