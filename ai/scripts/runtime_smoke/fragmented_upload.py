"""Exercise fragmented multipart uploads over local HTTP."""

import http.client
import os
import json
import uuid
from io import BytesIO

from PIL import Image

mode = os.environ["RASID_AI_RUNTIME_MODE"]
key = os.environ["RASID_AI_SERVICE_KEY"]

with BytesIO() as buffer:
    with Image.new("RGB", (600, 300), "white") as image:
        image.save(buffer, format="PNG")
    data = buffer.getvalue()

boundary = uuid.uuid4().hex

body = (
    f"--{boundary}\r\n"
    'Content-Disposition: form-data; name="file"; '
    'filename="synthetic.png"\r\n'
    "Content-Type: image/png\r\n\r\n"
).encode() + data + f"\r\n--{boundary}--\r\n".encode()


def send(payload, chunk_size):
    connection = http.client.HTTPConnection(
        "127.0.0.1", 8000, timeout=80
    )

    try:
        chunks = (
            payload[i:i + chunk_size]
            for i in range(0, len(payload), chunk_size)
        )

        connection.request(
            "POST",
            "/v1/analyze/image",
            body=chunks,
            headers={
                "X-Service-Key": key,
                "X-Request-Id": str(uuid.uuid4()),
                "Content-Type": (
                    f"multipart/form-data; boundary={boundary}"
                ),
            },
            encode_chunked=True,
        )

        response = connection.getresponse()
        return response.status, json.loads(response.read())
    finally:
        connection.close()


for size in (1, 7, 64):
    status, result = send(body, size)

    assert status == 200, (size, status, result)
    assert result["verdict"] == "Unsure"
    assert result["ocrText"] == ""
    assert set(result["agents"].values()) == {"Skipped"}

    if mode == "offline-bilingual-draft":
        assert set(result["summary"]) == {"ar", "en"}
    else:
        assert isinstance(result["summary"], str)

    print(f"PASS: Fragmented upload | Chunk size={size}")


status, result = send(body[:-10], 7)
assert status == 400, (status, result)

print("PASS: Truncated chunked multipart")
print("ALL FRAGMENTED UPLOAD TESTS PASSED:", mode)
