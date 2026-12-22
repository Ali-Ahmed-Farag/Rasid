"""Invoke local OCR through the isolated worker process."""

import sys

from rasid_ai.errors import ServiceError
from rasid_ai.image_validation import ImageLimits, MEDIA_FORMATS
from rasid_ai.ocr_process import run_ocr_process


async def extract_ocr_text(
    data: bytes,
    *,
    media_type: str,
    limits: ImageLimits,
    memory_bytes: int,
    cpu_seconds: int,
    timeout_seconds: float,
    max_output_bytes: int,
) -> str:
    if type(limits) is not ImageLimits:
        raise ServiceError("internal_error")

    for value in (memory_bytes, cpu_seconds):
        if type(value) is not int or value <= 0:
            raise ServiceError("internal_error")

    if type(data) is not bytes:
        raise ServiceError("image_unsupported")

    if len(data) > limits.max_bytes:
        raise ServiceError("file_too_large")

    if type(media_type) is not str or media_type not in MEDIA_FORMATS:
        raise ServiceError("unsupported_media_type")

    output = await run_ocr_process(
        [
            sys.executable, "-B", "-m",
            "rasid_ai.ocr_worker_main",
            media_type,
            str(limits.max_bytes),
            str(limits.max_side),
            str(limits.max_pixels),
            str(memory_bytes),
            str(cpu_seconds),
        ],
        payload=data,
        timeout_seconds=timeout_seconds,
        max_output_bytes=max_output_bytes,
    )

    try:
        return output.decode("utf-8").strip()
    except UnicodeError:
        pass

    raise ServiceError("internal_error")
