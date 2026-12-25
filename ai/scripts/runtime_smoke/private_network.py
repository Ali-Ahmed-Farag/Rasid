"""Verify offline API integration over a private Docker network."""

import json
import os
import uuid
import urllib.request
import urllib.error
from io import BytesIO

from PIL import Image

BASE_URL = "http://rasid-ai:8000"
MODE = os.environ["RASID_AI_RUNTIME_MODE"]
KEY = os.environ["RASID_AI_SERVICE_KEY"]


def send(path, data=None, media_type=None, authenticated=True):
    request_id = str(uuid.uuid4())
    headers = {
        "Accept": "application/json",
        "X-Request-Id": request_id,
    }

    if authenticated:
        headers["X-Service-Key"] = KEY

    if media_type:
        headers["Content-Type"] = media_type

    request = urllib.request.Request(
        BASE_URL + path, data=data, headers=headers
    )

    try:
        response = urllib.request.urlopen(
            request, timeout=80 if path.endswith("/image") else 25
        )
    except urllib.error.HTTPError as error:
        response = error

    with response:
        assert response.headers["X-Request-Id"] == request_id
        return response.status, json.load(response)


def verify_analysis(status, result):
    assert status == 200
    assert result["verdict"] == "Unsure"
    assert result["category"] is None
    assert result["confidence"] == 0
    assert result["reasons"] == []
    assert result["sources"] == []

    if MODE == "offline-bilingual-draft":
        assert set(result["summary"]) == {"ar", "en"}
    else:
        assert isinstance(result["summary"], str)


status, health = send("/v1/health", authenticated=False)
assert status == 200
assert health["status"] == "degraded"
assert health["activeModel"] == MODE
print("PASS: Health")

for name, content in (
    ("English", "Synthetic integration test"),
    ("Arabic", "اختبار التكامل التجريبي"),
    ("Mixed", "Rasid اختبار التكامل"),
):
    status, result = send(
        "/v1/analyze/text",
        json.dumps({"content": content}).encode("utf-8"),
        "application/json",
    )
    verify_analysis(status, result)
    print("PASS: Text", name)

status, result = send(
    "/v1/analyze/link",
    json.dumps({"url": "https://example.org"}).encode(),
    "application/json",
)
verify_analysis(status, result)
print("PASS: Link")

with BytesIO() as buffer:
    with Image.new("RGB", (600, 300), "white") as image:
        image.save(buffer, format="PNG")
    image_data = buffer.getvalue()

boundary = uuid.uuid4().hex

body = (
    f"--{boundary}\r\n"
    'Content-Disposition: form-data; name="file"; '
    'filename="image.png"\r\n'
    "Content-Type: image/png\r\n\r\n"
).encode() + image_data + f"\r\n--{boundary}--\r\n".encode()

status, result = send(
    "/v1/analyze/image",
    body,
    f"multipart/form-data; boundary={boundary}",
)

verify_analysis(status, result)
assert result["ocrText"] == ""
assert set(result["agents"].values()) == {"Skipped"}
print("PASS: Image")

status, _ = send(
    "/v1/analyze/text",
    b'{"content":"Synthetic test"}',
    "application/json",
    authenticated=False,
)
assert status == 401
print("PASS: Authentication rejection")

print("ALL PRIVATE NETWORK TESTS PASSED:", MODE)
