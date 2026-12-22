"""Run trusted local OCR worker commands with bounded output and cleanup."""

import asyncio
import math
import os
import signal

from rasid_ai.errors import ServiceError


async def run_ocr_process(
    command,
    *,
    payload: bytes,
    timeout_seconds: float,
    max_output_bytes: int,
) -> bytes:
    """Run an application-owned command, never arguments supplied by a user.

    The child starts a new process group on Linux. Timeout, cancellation
    and output overflow kill the group and reap the direct child.
    Memory and CPU limits must also be applied inside the worker.
    """
    if (
        type(command) not in (list, tuple)
        or not command
        or any(type(part) is not str or not part for part in command)
        or type(payload) is not bytes
        or type(timeout_seconds) not in (int, float)
        or not math.isfinite(timeout_seconds)
        or timeout_seconds <= 0
        or type(max_output_bytes) is not int
        or max_output_bytes <= 0
    ):
        raise ServiceError("internal_error")

    process = None
    spawn_task = None
    tasks = []
    output = None
    error_code = None

    async def send_input():
        try:
            process.stdin.write(payload)
            await process.stdin.drain()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            process.stdin.close()
            try:
                await process.stdin.wait_closed()
            except (BrokenPipeError, ConnectionResetError):
                pass

    async def read_output():
        result = bytearray()
        while True:
            chunk = await process.stdout.read(
                min(65536, max_output_bytes + 1 - len(result))
            )
            if not chunk:
                return bytes(result)
            result.extend(chunk)
            if len(result) > max_output_bytes:
                raise ValueError("Worker output limit exceeded.")

    try:
        async with asyncio.timeout(timeout_seconds):
            spawn_task = asyncio.create_task(
                asyncio.create_subprocess_exec(
                    *command,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.DEVNULL,
                    start_new_session=True,
                    limit=min(max_output_bytes + 1, 65536),
                )
            )
            # Preserve the process handle if cancellation occurs during spawn.
            process = await asyncio.shield(spawn_task)
            tasks = [
                asyncio.create_task(send_input()),
                asyncio.create_task(read_output()),
                asyncio.create_task(process.wait()),
            ]
            results = await asyncio.gather(*tasks)
            if results[2] != 0:
                error_code = {
                    10: "file_too_large",
                    11: "unsupported_media_type",
                    12: "image_unsupported",
                }.get(results[2], "internal_error")
            else:
                output = results[1]
    except TimeoutError:
        error_code = "ai_timeout"
    except asyncio.CancelledError:
        raise
    except Exception:
        error_code = "internal_error"
    finally:
        if process is None and spawn_task is not None:
            try:
                process = await asyncio.shield(spawn_task)
            except Exception:
                pass

        if process is not None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

        for task in tasks:
            if not task.done():
                task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        if process is not None:
            while await process.stdout.read(65536):
                pass
            await process.wait()

    if error_code is not None:
        raise ServiceError(error_code) from None
    return output
