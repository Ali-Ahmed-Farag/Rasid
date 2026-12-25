import json
import os
import urllib.request
import urllib.error
import uuid

BASE = "http://127.0.0.1:8000"
MODE = os.environ["RASID_AI_RUNTIME_MODE"]
KEY = os.environ["RASID_AI_SERVICE_KEY"]
BILINGUAL = MODE == "offline-bilingual-draft"


def request(path, payload=None, authenticated=True):
    headers = {"X-Request-Id": str(uuid.uuid4())}
    data = None

    if authenticated:
        headers["X-Service-Key"] = KEY

    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        BASE + path,
        data=data,
        headers=headers,
        method="GET" if payload is None else "POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.status, json.load(res)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


def check_analysis(status, result):
    assert status == 200, (status, result)
    assert result["verdict"] == "Unsure"
    assert result["category"] is None
    assert result["confidence"] == 0
    assert result["sources"] == []
    assert result["reasons"] == []

    if BILINGUAL:
        assert set(result["summary"]) == {"ar", "en"}
        assert all(result["summary"].values())
    else:
        assert isinstance(result["summary"], str)

status, result = request("/v1/health", authenticated=False)

assert status == 200
assert result["status"] == "degraded"
assert result["version"] == f"0.1.0-{MODE}"
assert result["activeModel"] == MODE

print("PASS: Health", MODE)

for content in (
    "رسالة عربية تجريبية",
    "Synthetic English message",
    "Mixed Arabic رسالة test",
):
    status, result = request(
        "/v1/analyze/text",
        {"content": content},
    )
    check_analysis(status, result)

print("PASS: Arabic, English and mixed text")

status, result = request(
    "/v1/analyze/link",
    {"url": "https://example.org"},
)
check_analysis(status, result)

print("PASS: Link")

for route, payload in (
    ("text", {"content": "Synthetic test"}),
    ("link", {"url": "https://example.org"}),
    ("image", {}),
):
    status, result = request(
        f"/v1/analyze/{route}",
        payload,
        authenticated=False,
    )
    assert status == 401, (route, status)

print("PASS: Authentication")

status, result = request(
    "/v1/analyze/text",
    {"content": ""},
)
assert status == 400

print("PASS: Invalid text rejection")
print("ALL HTTP SMOKE TESTS PASSED:", MODE)
