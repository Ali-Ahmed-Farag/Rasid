"""Test local OCR subprocess execution."""

import sys
import unittest

from rasid_ai.errors import ServiceError
from rasid_ai.ocr_process import run_ocr_process


class OcrProcessTests(unittest.IsolatedAsyncioTestCase):

    async def run_worker(self, code, **overrides):
        options = {
            "payload": b"synthetic input",
            "timeout_seconds": 2,
            "max_output_bytes": 1024,
        }
        options.update(overrides)
        return await run_ocr_process(
            [sys.executable, "-c", code],
            **options,
        )

    async def test_success(self):
        result = await self.run_worker(
            "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"
        )
        self.assertEqual(result, b"synthetic input")

    async def test_timeout(self):
        with self.assertRaises(ServiceError) as caught:
            await self.run_worker(
                "import time; time.sleep(10)",
                timeout_seconds=0.2,
            )
        self.assertEqual(caught.exception.code, "ai_timeout")

    async def test_output_overflow(self):
        with self.assertRaises(ServiceError) as caught:
            await self.run_worker(
                "print('x' * 2048)"
            )
        self.assertEqual(caught.exception.code, "internal_error")

    async def test_worker_failure(self):
        with self.assertRaises(ServiceError) as caught:
            await self.run_worker("raise SystemExit(1)")
        self.assertEqual(caught.exception.code, "internal_error")

    async def test_cancellation(self):
        import asyncio

        task = asyncio.create_task(
            self.run_worker("import time; time.sleep(10)")
        )
        await asyncio.sleep(0.1)
        task.cancel()

        with self.assertRaises(asyncio.CancelledError):
            await task

    async def test_exact_output_limit(self):
        result = await self.run_worker(
            "import sys; sys.stdout.write('x' * 1024)"
        )
        self.assertEqual(result, b"x" * 1024)

    async def test_invalid_configuration(self):
        for options in (
            {"timeout_seconds": 0},
            {"timeout_seconds": float("inf")},
            {"max_output_bytes": 0},
            {"payload": "invalid"},
        ):
            with self.subTest(options=options):
                with self.assertRaises(ServiceError) as caught:
                    await self.run_worker("pass", **options)
                self.assertEqual(caught.exception.code, "internal_error")

    async def test_missing_executable(self):
        with self.assertRaises(ServiceError) as caught:
            await run_ocr_process(
                ["/nonexistent/ocr-worker"],
                payload=b"",
                timeout_seconds=2,
                max_output_bytes=1024,
            )
        self.assertEqual(caught.exception.code, "internal_error")

    async def test_process_group_cleanup(self):
        import os
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            marker = Path(directory) / "child.pid"
            code = (
                "import subprocess, time, sys\n"
                "from pathlib import Path\n"
                "child = subprocess.Popen([sys.executable, '-c', "
                "'import time; time.sleep(60)'])\n"
                f"Path({str(marker)!r}).write_text(str(child.pid))\n"
                "time.sleep(60)\n"
            )

            with self.assertRaises(ServiceError) as caught:
                await self.run_worker(code, timeout_seconds=1)

            self.assertEqual(caught.exception.code, "ai_timeout")
            pid = int(marker.read_text())

            try:
                state = Path(f"/proc/{pid}/stat").read_text().split(") ")[1][0]
            except FileNotFoundError:
                return

            self.assertEqual(state, "Z")

    async def test_continuous_output_cleanup(self):
        with self.assertRaises(ServiceError) as caught:
            await self.run_worker(
                "import os\nwhile True: os.write(1, b'x' * 65536)",
                max_output_bytes=1024,
            )
        self.assertEqual(caught.exception.code, "internal_error")

    async def test_worker_error_mapping(self):
        for exit_code, expected in (
            (10, "file_too_large"),
            (11, "unsupported_media_type"),
            (12, "image_unsupported"),
            (99, "internal_error"),
        ):
            with self.subTest(exit_code=exit_code):
                with self.assertRaises(ServiceError) as caught:
                    await self.run_worker(
                        f"raise SystemExit({exit_code})"
                    )
                self.assertEqual(caught.exception.code, expected)
