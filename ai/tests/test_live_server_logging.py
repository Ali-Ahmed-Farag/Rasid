"""Verify live Uvicorn tracing and logging with fictional runtime assets."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID, uuid4


SERVER_SCRIPT = """
import logging
import sys
from pathlib import Path
from uuid import UUID, uuid4

import uvicorn

from rasid_ai.app import RuntimeState, create_app
from rasid_ai.logging_config import build_logging_config

app = create_app(
    Path(sys.argv[1]),
    lambda config: RuntimeState(3, True, True, True, True),
    version="live-test-version",
    request_logger=logging.getLogger("rasid-ai.requests"),
    trace_id_resolver=lambda value: UUID(value) if value else uuid4(),
)

async def fictional_failure():
    raise RuntimeError("fictional-live-exception-sentinel")

app.add_api_route(
    "/v1/analyze/text", fictional_failure, methods=["POST"]
)

uvicorn.run(
    app,
    fd=int(sys.argv[2]),
    log_config=build_logging_config("live-test-version"),
    access_log=False,
)
"""


@unittest.skipUnless(
    os.name == "posix",
    "Live socket inheritance requires POSIX; run in the Linux test container.",
)
class LiveServerLoggingTests(unittest.TestCase):
    def test_live_server_preserves_trace_and_excludes_sensitive_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "embeddings.json"
            config.write_text(
                json.dumps({
                    "modelId": "fictional/model", "version": "fictional-revision", "modelSlug": "fictional-live-model",
                    "vectorSize": 3,
                }),
                encoding="utf-8",
            )

            with socket.socket() as listener:
                listener.bind(("127.0.0.1", 0))
                listener.listen(16)
                port = listener.getsockname()[1]
                base_url = f"http://127.0.0.1:{port}"

                with (
                    (root / "stdout.log").open("w+") as stdout,
                    (root / "stderr.log").open("w+") as stderr,
                ):
                    process = subprocess.Popen(
                        [
                            sys.executable, "-B", "-c", SERVER_SCRIPT,
                            str(config), str(listener.fileno()),
                        ],
                        pass_fds=(listener.fileno(),),
                        stdout=stdout,
                        stderr=stderr,
                    )
                    try:
                        deadline = time.monotonic() + 10
                        ready = False

                        while time.monotonic() < deadline:
                            if process.poll() is not None:
                                break
                            try:
                                with urlopen(
                                    base_url + "/v1/health", timeout=0.2
                                ) as response:
                                    if response.status == 200:
                                        ready = True
                                        break
                            except (URLError, TimeoutError, OSError):
                                time.sleep(0.05)

                        self.assertTrue(ready, "Test Uvicorn server did not become ready.")

                        health_id = str(uuid4())
                        health_request = Request(
                            base_url + "/v1/health",
                            headers={"X-Request-Id": health_id},
                        )
                        with urlopen(health_request, timeout=2) as response:
                            health = json.load(response)
                            self.assertEqual(
                                response.headers["X-Request-Id"], health_id
                            )
                        self.assertEqual(health, {
                            "status": "ok",
                            "version": "live-test-version",
                            "activeModel": "fictional-live-model",
                        })

                        error_id = str(uuid4())
                        error_request = Request(
                            base_url
                            + "/v1/analyze/text?private=fictional-live-query-sentinel",
                            data=b"fictional-live-body-sentinel",
                            headers={
                                "X-Request-Id": error_id,
                                "X-Service-Key": "fictional-live-key-sentinel",
                                "Content-Type": "application/json",
                            },
                            method="POST",
                        )
                        with self.assertRaises(HTTPError) as captured:
                            urlopen(error_request, timeout=2)

                        with captured.exception as response:
                            self.assertEqual(response.code, 500)
                            error = json.load(response)
                            self.assertEqual(
                                response.headers["X-Request-Id"], error_id
                            )
                        self.assertEqual(error["code"], "internal_error")
                        self.assertEqual(error["traceId"], error_id)
                    finally:
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=5)

                    stdout.seek(0)
                    stderr.seek(0)
                    log_text = stdout.read()
                    error_text = stderr.read()

                    for sentinel in (
                        "fictional-live-query-sentinel",
                        "fictional-live-body-sentinel",
                        "fictional-live-key-sentinel",
                        "fictional-live-exception-sentinel",
                        "fictional-live-model",
                    ):
                        self.assertNotIn(sentinel, log_text + error_text)

                    records = [
                        json.loads(line)
                        for line in log_text.splitlines()
                        if line.strip()
                    ]
                    ids = {
                        record["traceId"]
                        for record in records
                        if "traceId" in record
                    }
                    self.assertIn(health_id, ids)
                    self.assertIn(error_id, ids)
                    self.assertTrue(records)
                    error_records = [
                        record for record in records
                        if record["level"] == "ERROR"
                    ]
                    self.assertTrue(error_records)
                    for record in error_records:
                        self.assertEqual(record.get("traceId"), error_id)
                        self.assertEqual(
                            record.get("errorCode"), "internal_error"
                        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
