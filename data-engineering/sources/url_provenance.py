"""URL-aware provenance validator for DE-T-020/DE-T-021 follow-up.

Separate, purely structural validation for URL-shaped provenance
references (AraFacts `source_url` / `claim_urls` / `evidence_urls`).
This module deliberately does NOT reuse the generic prose PII scrub:
scrubbing a URL as text replaces identifier-like digit runs with
placeholders and breaks the link, which is exactly the failure the
URL-component audit documented. Equally, this validator grants no
rights: passing it means only that a URL has a supported, unambiguous
structure for its domain. Licence, provenance truth, and source
acceptance remain DE-T-021/owner decisions.

Fail-closed rules: only absolute http/https URLs with a host, no
credentials, no non-default port, and no fragment are considered;
the registered domain must be in the supported table below and the
path/query must match one of that domain's explicit templates.
Publication identifiers are recognised **only** in the ID positions
of those templates — never by globally exempting numeric strings.
Known tracking parameters are removed deterministically. Anything
unsupported, malformed, or ambiguous is rejected with a reason code.

This is a provisional DE-local component (TD-AI-02 still open): it
defines no storage path, API, or shared schema.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlsplit, urlunsplit

# --- reason codes (stable, testable) -----------------------------------
MALFORMED_URL = "MALFORMED_URL"
UNSUPPORTED_SCHEME = "UNSUPPORTED_SCHEME"
MISSING_HOST = "MISSING_HOST"
CREDENTIALS_PRESENT = "CREDENTIALS_PRESENT"
UNSUPPORTED_PORT = "UNSUPPORTED_PORT"
UNSUPPORTED_FRAGMENT = "UNSUPPORTED_FRAGMENT"
UNKNOWN_DOMAIN = "UNKNOWN_DOMAIN"
TEMPLATE_MISMATCH = "TEMPLATE_MISMATCH"
SUSPICIOUS_EMAIL = "SUSPICIOUS_EMAIL"
SUSPICIOUS_PHONE_LIKE = "SUSPICIOUS_PHONE_LIKE"
SUSPICIOUS_SECRET_PARAM = "SUSPICIOUS_SECRET_PARAM"
SUSPICIOUS_SECRET_VALUE = "SUSPICIOUS_SECRET_VALUE"

# --- segment classes (structural shapes only; values never printed) ----
_WORD = r"[^\d/@:?#\s]{1,80}"                 # no digits, no '@'
_SHORTNUM = r"\d{1,5}"
_LONGNUM = r"\d{10,25}"
_NUM5 = r"\d{5,25}"
_MIXED = r"[A-Za-z0-9][A-Za-z0-9._%-]{0,79}"  # must also contain a digit (checked in code)
_USER = r"[A-Za-z0-9_]{1,30}"
_CODE = r"[A-Za-z0-9_-]{4,32}"


def _mixed_ok(seg: str) -> bool:
    return bool(re.fullmatch(_MIXED, seg)) and any(c.isdigit() for c in seg) and any(c.isalpha() for c in seg)


def _seg_ok(pattern: str, seg: str) -> bool:
    if pattern == "MIXED":
        return _mixed_ok(seg)
    return bool(re.fullmatch(pattern, seg))


@dataclass(frozen=True)
class _Template:
    template_id: str
    path_spec: tuple[str, ...] | None = None      # None = any path handled by custom rule
    required_query: frozenset[str] = frozenset()  # query keys that must be present
    id_query_keys: frozenset[str] = frozenset()   # query keys whose values are publication IDs


# Audited domain templates (registered domain -> templates). This table is
# the complete supported surface; anything else is rejected fail-closed.
_TEMPLATES: dict[str, tuple[_Template, ...]] = {
    "misbar.com": (_Template("misbar-article", (_WORD, _SHORTNUM, _SHORTNUM, _SHORTNUM, "MIXED_or_WORD")),),
    "fatabyyano.net": (_Template("fatabyyano-article", ("MIXED_or_WORD", "")),),
    "afp.com": (_Template("afp-article", (_WORD, "MIXED_or_WORD")),),
    "verify-sy.com": (_Template("verify-sy-article", (_WORD, _SHORTNUM, "MIXED")),),
    "maharat-news.com": (_Template("maharat-article", ("MIXED",)),),
    "facebook.com": (
        _Template("fb-profile-post", (_WORD, _WORD, _LONGNUM, "")),
        _Template("fb-profile-post-mixed", ("MIXED", _WORD, _LONGNUM, "")),
        _Template("fb-numeric-post", (_LONGNUM, _WORD, _LONGNUM, "")),
        _Template("fb-story-query", (_WORD,), frozenset({"story_fbid"}), frozenset({"id", "story_fbid"})),
        _Template("fb-id-query", (_WORD,), frozenset({"id"}), frozenset({"id", "story_fbid"})),
    ),
    "twitter.com": (_Template("twitter-status", (_USER, "status", _LONGNUM)),),
    "youtube.com": (_Template("youtube-watch", ("watch",), frozenset({"v"}), frozenset({"v"})),),
    "youtu.be": (_Template("youtu-be-code", (_CODE,)),),
    "perma.cc": (_Template("perma-code", (_CODE,)),),
    "archive.vn": (_Template("archive-vn-code", (_CODE,)),),
    "wikipedia.org": (_Template("wikipedia-article", ("wiki", "MIXED_or_WORD")),),
    "bbc.com": (_Template("bbc-article", (_WORD, "MIXED_or_WORD")),),
}

# Resolve segment aliases used above.
_ALIASES = {"MIXED_or_WORD": (_WORD, "MIXED")}


def _spec_matches(spec: str, seg: str) -> bool:
    if spec in _ALIASES:
        return any(_seg_ok(p, seg) for p in _ALIASES[spec])
    if spec == "status" or spec == "watch" or spec == "wiki":
        return seg == spec
    return _seg_ok(spec, seg)


def _path_matches2(spec: tuple[str, ...], path: str) -> bool:
    trailing = bool(spec) and spec[-1] == ""
    specs = spec[:-1] if trailing else spec
    segs = path.split("/")[1:]
    if trailing:
        if not segs or segs[-1] != "":
            return False
        segs = segs[:-1]
    if len(segs) != len(specs):
        return False
    return all(_spec_matches(p, s) for p, s in zip(specs, segs))


_MULTI_SUFFIXES = {"co.uk", "com.eg", "gov.eg", "edu.eg", "com.sa", "net.sa", "org.sa", "edu.sa", "gov.sa", "com.jo", "co.il", "com.au", "co.nz"}

# Tracking parameters removed deterministically (exact names + utm_* prefix).
_TRACKING_EXACT = frozenset({"fbclid", "gclid", "feature", "ref", "igshid", "ocid", "si"})
_SECRET_KEY_HINTS = ("token", "secret", "password", "passwd", "auth", "session", "api_key", "apikey")
_EMAIL_RE = re.compile(r"[^@\s/]+@[^@\s/]+")
_JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}")
_PHONE_LIKE_RE = re.compile(r"\d[\d-]{6,}\d")
_CONTROL_RE = re.compile(r"[\x00-\x20\x7f]")


def _is_tracking(key: str) -> bool:
    k = key.lower()
    return k in _TRACKING_EXACT or k.startswith("utm_")


@dataclass(frozen=True)
class UrlValidation:
    accepted: bool
    normalized_url: str | None
    domain: str | None
    template_id: str | None
    reasons: tuple[str, ...]
    has_account_identifier: bool = False
    tracking_removed: int = 0


def _registered_domain(host: str) -> str:
    parts = host.lower().split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in _MULTI_SUFFIXES:
        return ".".join(parts[-3:])
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return host.lower()


def validate_url(value: object) -> UrlValidation:
    """Validate one URL string fail-closed; never raises on bad input types."""
    if not isinstance(value, str) or not value.strip() or _CONTROL_RE.search(value):
        return UrlValidation(False, None, None, None, (MALFORMED_URL,))
    try:
        sp = urlsplit(value)
    except ValueError:
        return UrlValidation(False, None, None, None, (MALFORMED_URL,))
    scheme = sp.scheme.lower()
    if scheme not in ("http", "https"):
        return UrlValidation(False, None, None, None, (UNSUPPORTED_SCHEME,))
    try:
        host = sp.hostname or ""
        port = sp.port
    except ValueError:
        return UrlValidation(False, None, None, None, (MALFORMED_URL,))
    if not host:
        return UrlValidation(False, None, None, None, (MISSING_HOST,))
    if sp.username is not None or sp.password is not None:
        return UrlValidation(False, None, host, None, (CREDENTIALS_PRESENT,))
    default_port = 443 if scheme == "https" else 80
    if port is not None and port != default_port:
        return UrlValidation(False, None, host, None, (UNSUPPORTED_PORT,))
    domain = _registered_domain(host)
    templates = _TEMPLATES.get(domain)
    if templates is None:
        return UrlValidation(False, None, domain, None, (UNKNOWN_DOMAIN,))
    if sp.fragment:
        return UrlValidation(False, None, domain, None, (UNSUPPORTED_FRAGMENT,))

    pairs = parse_qsl(sp.query, keep_blank_values=True)
    keys = [k for k, _ in pairs]

    # Suspicious-content scans that do not depend on the template outcome.
    if _EMAIL_RE.search(value):
        return UrlValidation(False, None, domain, None, (SUSPICIOUS_EMAIL,))
    if _JWT_RE.search(value):
        return UrlValidation(False, None, domain, None, (SUSPICIOUS_SECRET_VALUE,))
    if any(any(hint in k.lower() for hint in _SECRET_KEY_HINTS) for k in keys):
        return UrlValidation(False, None, domain, None, (SUSPICIOUS_SECRET_PARAM,))

    matched: _Template | None = None
    for tmpl in templates:
        if tmpl.path_spec is not None and not _path_matches2(tmpl.path_spec, sp.path):
            continue
        non_tracking = {k for k in keys if not _is_tracking(k)}
        if tmpl.template_id in ("fb-story-query", "fb-id-query"):
            allowed = set(tmpl.id_query_keys)
            if not non_tracking.issubset(allowed):
                continue
            vals = dict(pairs)
            if not tmpl.required_query.issubset(vals.keys()):
                continue
            if not all(re.fullmatch(_NUM5, vals[k]) for k in tmpl.required_query):
                continue
            matched = tmpl
            break
        if tmpl.template_id == "youtube-watch":
            vals = dict(pairs)
            if "v" not in vals or not re.fullmatch(_CODE, vals["v"]):
                continue
            if not non_tracking.issubset({"v"}):
                continue
            matched = tmpl
            break
        # Article/archive templates: only tracking query keys may be present.
        if non_tracking:
            continue
        matched = tmpl
        break
    if matched is None:
        return UrlValidation(False, None, domain, None, (TEMPLATE_MISMATCH,))

    # Phone-like digit runs in non-identifier text segments are suspicious;
    # numeric publication IDs are accepted only in template ID positions.
    segments = [s for s in sp.path.split("/") if s]
    spec = matched.path_spec or ()
    core_specs = spec[:-1] if spec and spec[-1] == "" else spec
    for seg, spattern in zip(segments, core_specs):
        if spattern in _ALIASES:
            # Mixed/word slugs may still carry a hyphenated phone-like run;
            # pure alphanumeric publication codes are unaffected.
            if re.search(r"\d{2,}-\d{2,}", seg):
                return UrlValidation(False, None, domain, matched.template_id, (SUSPICIOUS_PHONE_LIKE,))
            continue
        if spattern in (_LONGNUM, _NUM5, _CODE):
            continue
        if _PHONE_LIKE_RE.search(seg):
            return UrlValidation(False, None, domain, matched.template_id, (SUSPICIOUS_PHONE_LIKE,))
    for k, val in pairs:
        if k in matched.id_query_keys or _is_tracking(k):
            continue
        if _PHONE_LIKE_RE.search(val):
            return UrlValidation(False, None, domain, matched.template_id, (SUSPICIOUS_PHONE_LIKE,))

    kept = sorted((k, v) for k, v in pairs if not _is_tracking(k))
    removed = len(pairs) - len(kept)
    query = "&".join(f"{k}={v}" for k, v in kept)
    netloc = host.lower()
    if port is not None and port != default_port:
        netloc = f"{host.lower()}:{port}"
    normalized = urlunsplit((scheme, netloc, sp.path, query, ""))
    has_account = matched.template_id in (
        "fb-profile-post", "fb-profile-post-mixed", "fb-numeric-post", "twitter-status",
    )
    return UrlValidation(
        accepted=True,
        normalized_url=normalized,
        domain=domain,
        template_id=matched.template_id,
        reasons=(),
        has_account_identifier=has_account,
        tracking_removed=removed,
    )


class UrlListParseError(ValueError):
    """A stored list-like URL field value could not be parsed structurally."""


def parse_url_list(value: object) -> tuple[str, ...]:
    """Parse a stored tuple/list-repr URL field into individual URL strings.

    Accepts a real list/tuple of strings, or the Python-repr string form
    used by AraFacts `claim_urls`/`evidence_urls`. The exact missing
    marker `"nan"` yields an empty tuple. Anything else raises
    UrlListParseError (fail-closed at the field level).
    """
    if isinstance(value, (list, tuple)):
        items = list(value)
    elif isinstance(value, str) and value == "nan":
        return ()
    elif isinstance(value, str):
        try:
            parsed = ast.literal_eval(value)
        except Exception:
            raise UrlListParseError("unparseable list representation") from None
        if not isinstance(parsed, (list, tuple)):
            raise UrlListParseError("list representation did not produce a list/tuple")
        items = list(parsed)
    else:
        raise UrlListParseError("unsupported field type")
    if not all(isinstance(x, str) for x in items):
        raise UrlListParseError("non-string element in URL list")
    return tuple(items)
