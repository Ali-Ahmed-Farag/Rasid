"""Verify resource limits in an isolated process."""

import subprocess
import sys
import unittest


class OcrResourceTests(unittest.TestCase):

    def test_resource_limits(self):
        code = """
import resource
from rasid_ai.ocr_resources import apply_resource_limits

memory = 512 * 1024 * 1024
apply_resource_limits(memory_bytes=memory, cpu_seconds=5)

assert resource.getrlimit(resource.RLIMIT_AS) == (memory, memory)
assert resource.getrlimit(resource.RLIMIT_CPU) == (5, 5)
assert resource.getrlimit(resource.RLIMIT_CORE) == (0, 0)
assert resource.getrlimit(resource.RLIMIT_FSIZE) == (0, 0)
"""
        subprocess.run(
            [sys.executable, "-B", "-c", code],
            check=True,
            timeout=10,
        )

    def test_memory_exhaustion(self):
        code = """
from rasid_ai.ocr_resources import apply_resource_limits

apply_resource_limits(memory_bytes=64 * 1024 * 1024, cpu_seconds=5)

try:
    bytearray(128 * 1024 * 1024)
except MemoryError:
    raise SystemExit(0)

raise SystemExit(1)
"""
        subprocess.run(
            [sys.executable, "-B", "-c", code],
            check=True, timeout=10,
        )

    def test_cpu_exhaustion(self):
        import signal

        code = """
from rasid_ai.ocr_resources import apply_resource_limits

apply_resource_limits(memory_bytes=128 * 1024 * 1024, cpu_seconds=1)

while True:
    pass
"""
        result = subprocess.run(
            [sys.executable, "-B", "-c", code],
            timeout=10,
        )
        self.assertEqual(result.returncode, -signal.SIGKILL)
