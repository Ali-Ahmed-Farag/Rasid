import os
import json
import base64
import urllib.request
import urllib.error
import uuid
import time

MODE = os.environ["RASID_AI_RUNTIME_MODE"]
KEY = os.environ["RASID_AI_SERVICE_KEY"]
BILINGUAL = MODE == "offline-bilingual-draft"


def upload(data, media_type="image/png"):
    boundary = uuid.uuid4().hex

    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; '
        'filename="synthetic.png"\r\n'
        f"Content-Type: {media_type}\r\n\r\n"
    ).encode() + data + (
        f"\r\n--{boundary}--\r\n"
    ).encode()

    req = urllib.request.Request(
        "http://127.0.0.1:8000/v1/analyze/image",
        data=body,
        headers={
            "X-Service-Key": KEY,
            "X-Request-Id": str(uuid.uuid4()),
            "Content-Type": (
                f"multipart/form-data; boundary={boundary}"
            ),
        },
        method="POST",
    )

    start = time.monotonic()

    try:
        with urllib.request.urlopen(req, timeout=80) as res:
            return res.status, json.load(res), time.monotonic() - start
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc), time.monotonic() - start


with open("/tmp/rasid-rt08-fixtures.json") as f:
    fixtures = json.load(f)

for fixture in fixtures:
    status, result, elapsed = upload(
        base64.b64decode(fixture["data"])
    )

    assert status == 200, (fixture["name"], status, result)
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

    actual = result["ocrText"]
    normalized = actual.replace("\u200e", "").replace("\u200f", "")

    assert normalized == fixture["expected"], (
        fixture["name"], actual, fixture["expected"]
    )

    if fixture["name"] == "blank":
        assert set(result["agents"].values()) == {"Skipped"}
    else:
        assert result["agents"]["messageAnalyzer"] == "Failed"
        assert result["agents"]["verdictWriter"] == "Succeeded"

    print(
        f"PASS: {fixture['name']} | "
        f"{elapsed:.3f}s | OCR={actual!r}"
    )

print("ALL REAL OCR HTTP TESTS PASSED:", MODE)
