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



from concurrent.futures import ThreadPoolExecutor

with open("/tmp/rasid-rt08-fixtures.json") as f:
    fixtures = json.load(f)


def run_case(fixture):
    status, result, elapsed = upload(
        base64.b64decode(fixture["data"])
    )

    assert status == 200, (status, result)
    assert result["verdict"] == "Unsure"

    actual = result["ocrText"]
    normalized = actual.replace("\u200e", "").replace("\u200f", "")

    assert normalized == fixture["expected"]

    if BILINGUAL:
        assert set(result["summary"]) == {"ar", "en"}
    else:
        assert isinstance(result["summary"], str)

    return fixture["name"], elapsed


start = time.monotonic()

with ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(run_case, fixtures))

total = time.monotonic() - start

for name, elapsed in results:
    print(f"PASS: Concurrent {name} | {elapsed:.3f}s")

print(f"Total wall time: {total:.3f}s")
print("ALL CONCURRENT OCR TESTS PASSED:", MODE)
