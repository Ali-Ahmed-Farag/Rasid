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



cases = [
    (
        "Unsupported media type",
        b"synthetic",
        "text/plain",
        415,
    ),
    (
        "Invalid PNG signature",
        b"not-a-png",
        "image/png",
        415,
    ),
    (
        "Corrupted PNG",
        b"\x89PNG\r\n\x1a\n",
        "image/png",
        422,
    ),
    (
        "Oversized upload",
        b"x" * (10 * 1024 * 1024 + 1),
        "image/png",
        413,
    ),
]

for name, data, media_type, expected in cases:
    status, result, elapsed = upload(data, media_type)

    assert status == expected, (
        name, status, expected, result
    )

    print(f"PASS: {name} | HTTP {status} | {elapsed:.3f}s")

print("ALL UPLOAD VALIDATION TESTS PASSED:", MODE)
