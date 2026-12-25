"""DE-T-021 follow-up: URL-aware provenance validator (synthetic fixtures only).

No real dataset URL is used as a fixture; every value below is invented
test data shaped like the audited templates.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sources.url_provenance import (  # noqa: E402
    CREDENTIALS_PRESENT,
    MALFORMED_URL,
    MISSING_HOST,
    SUSPICIOUS_EMAIL,
    SUSPICIOUS_PHONE_LIKE,
    SUSPICIOUS_SECRET_PARAM,
    SUSPICIOUS_SECRET_VALUE,
    TEMPLATE_MISMATCH,
    UNKNOWN_DOMAIN,
    UNSUPPORTED_FRAGMENT,
    UNSUPPORTED_PORT,
    UNSUPPORTED_SCHEME,
    UrlListParseError,
    parse_url_list,
    validate_url,
)

LONG_ID = "1234567890123456789"  # 19-digit synthetic publication id


class AcceptedTests(unittest.TestCase):
    def assert_accepted(self, url: str, template: str) -> str:
        r = validate_url(url)
        self.assertTrue(r.accepted, f"{url} -> {r.reasons}")
        self.assertEqual(r.template_id, template)
        self.assertIsNotNone(r.normalized_url)
        return r.normalized_url or ""

    def test_publisher_article_templates(self) -> None:
        self.assert_accepted("https://misbar.com/factcheck/2021/03/01/news-story2", "misbar-article")
        self.assert_accepted("https://fatabyyano.net/story-slug1/", "fatabyyano-article")
        self.assert_accepted("https://afp.com/news/story2", "afp-article")
        self.assert_accepted("https://verify-sy.com/factcheck/2021/story2", "verify-sy-article")
        self.assert_accepted("https://maharat-news.com/story2", "maharat-article")

    def test_facebook_templates(self) -> None:
        self.assert_accepted(f"https://www.facebook.com/somepage/posts/{LONG_ID}/", "fb-profile-post")
        self.assert_accepted(f"https://www.facebook.com/{LONG_ID}/posts/{LONG_ID}/", "fb-numeric-post")
        r = validate_url(f"https://www.facebook.com/someuser?story_fbid={LONG_ID}&id=100012345678901")
        self.assertTrue(r.accepted, r.reasons)
        self.assertEqual(r.template_id, "fb-story-query")

    def test_twitter_status_template(self) -> None:
        r = validate_url(f"https://twitter.com/someuser/status/{LONG_ID}")
        self.assertTrue(r.accepted, r.reasons)
        self.assertEqual(r.template_id, "twitter-status")
        self.assertTrue(r.has_account_identifier)

    def test_youtube_and_archive_templates(self) -> None:
        self.assert_accepted("https://www.youtube.com/watch?v=abcDEF123_-xyz", "youtube-watch")
        self.assert_accepted("https://youtu.be/abcDEF123_-xyz", "youtu-be-code")
        self.assert_accepted("https://perma.cc/Ab1Cd2Ef", "perma-code")
        self.assert_accepted("https://archive.vn/Ab1Cd2", "archive-vn-code")
        self.assert_accepted("https://en.wikipedia.org/wiki/Some_Topic", "wikipedia-article")
        self.assert_accepted("https://www.bbc.com/news/story2", "bbc-article")

    def test_canonical_url_is_preserved(self) -> None:
        url = f"https://twitter.com/someuser/status/{LONG_ID}"
        self.assertEqual(self.assert_accepted(url, "twitter-status"), url)


class TrackingRemovalTests(unittest.TestCase):
    def test_tracking_params_removed_deterministically(self) -> None:
        u1 = f"https://www.youtube.com/watch?v=abcDEF123_-xyz&feature=share&utm_source=feed&fbclid=zzz"
        u2 = "https://www.youtube.com/watch?utm_medium=x&v=abcDEF123_-xyz"
        r1, r2 = validate_url(u1), validate_url(u2)
        self.assertTrue(r1.accepted and r2.accepted)
        expected = "https://www.youtube.com/watch?v=abcDEF123_-xyz"
        self.assertEqual(r1.normalized_url, expected)
        self.assertEqual(r2.normalized_url, expected)
        self.assertEqual(r1.tracking_removed, 3)

    def test_normalization_is_idempotent(self) -> None:
        url = f"https://www.facebook.com/someuser?fbclid=zzz&story_fbid={LONG_ID}"
        once = validate_url(url)
        self.assertTrue(once.accepted)
        twice = validate_url(once.normalized_url or "")
        self.assertEqual(twice.normalized_url, once.normalized_url)
        self.assertEqual(twice.tracking_removed, 0)


class RejectedTests(unittest.TestCase):
    def assert_rejected(self, value: object, code: str) -> None:
        r = validate_url(value)  # must not raise
        self.assertFalse(r.accepted)
        self.assertIsNone(r.normalized_url)
        self.assertIn(code, r.reasons)

    def test_unsafe_and_missing_scheme(self) -> None:
        self.assert_rejected("javascript:alert(1)", UNSUPPORTED_SCHEME)
        self.assert_rejected("ftp://misbar.com/factcheck/2021/03/01/news2", UNSUPPORTED_SCHEME)
        self.assert_rejected("/relative/path", UNSUPPORTED_SCHEME)

    def test_missing_host_and_malformed(self) -> None:
        self.assert_rejected("https:///factcheck/2021", MISSING_HOST)
        self.assert_rejected("not a url", MALFORMED_URL)
        self.assert_rejected("", MALFORMED_URL)
        self.assert_rejected(None, MALFORMED_URL)
        self.assert_rejected(12345, MALFORMED_URL)
        self.assert_rejected(["https://twitter.com/a/status/1"], MALFORMED_URL)

    def test_credentials_and_ports(self) -> None:
        self.assert_rejected("https://user:pass@misbar.com/factcheck/2021/03/01/news2", CREDENTIALS_PRESENT)
        self.assert_rejected("https://misbar.com:8443/factcheck/2021/03/01/news2", UNSUPPORTED_PORT)
        self.assert_rejected("https://misbar.com:notaport/factcheck/2021/03/01/news2", MALFORMED_URL)

    def test_fragment_rejected(self) -> None:
        self.assert_rejected(f"https://twitter.com/someuser/status/{LONG_ID}#frag", UNSUPPORTED_FRAGMENT)

    def test_unknown_domain_and_template(self) -> None:
        self.assert_rejected("https://example.com/some/path", UNKNOWN_DOMAIN)
        self.assert_rejected("https://misbar.com/only-one-segment", TEMPLATE_MISMATCH)
        self.assert_rejected(f"https://www.facebook.com/somepage/posts/{LONG_ID}", TEMPLATE_MISMATCH)  # no trailing slash
        self.assert_rejected("https://www.youtube.com/watch?x=abcDEF123", TEMPLATE_MISMATCH)  # missing v

    def test_suspicious_values(self) -> None:
        self.assert_rejected("https://en.wikipedia.org/wiki/call-010-12345678-now", SUSPICIOUS_PHONE_LIKE)
        self.assert_rejected("https://www.youtube.com/watch?v=abcDEF123&token=xyz", SUSPICIOUS_SECRET_PARAM)
        self.assert_rejected(
            "https://www.youtube.com/watch?v=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.signaturepart",
            SUSPICIOUS_SECRET_VALUE,
        )
        r = validate_url("https://en.wikipedia.org/wiki/someone@example.com")
        self.assertFalse(r.accepted)
        self.assertIn(SUSPICIOUS_EMAIL, r.reasons)


class UrlListParsingTests(unittest.TestCase):
    def test_tuple_repr_parses_each_url(self) -> None:
        value = "('https://example.invalid/a', 'https://example.invalid/b')"
        self.assertEqual(
            parse_url_list(value),
            ("https://example.invalid/a", "https://example.invalid/b"),
        )

    def test_nan_marker_means_no_urls(self) -> None:
        self.assertEqual(parse_url_list("nan"), ())

    def test_malformed_representations_raise(self) -> None:
        for bad in ("('https://example.invalid/a'", "https://example.invalid/a", 123, None, "('ok', 5)"):
            with self.assertRaises(UrlListParseError):
                parse_url_list(bad)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
