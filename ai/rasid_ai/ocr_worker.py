"""Decode images and execute local OCR inside a restricted worker."""

import os
import subprocess

from io import BytesIO

from rasid_ai.image_validation import decode_image
from rasid_ai.errors import ServiceError


def recognize_image(data, *, media_type, limits):
    with decode_image(
        data, media_type=media_type, limits=limits
    ) as image:
        with BytesIO() as buffer:
            image.save(buffer, format="PNG")
            payload = buffer.getvalue()

    result = subprocess.run(
        ["tesseract", "stdin", "stdout",
         "-l", "eng+ara", "--oem", "1", "--psm", "3"],
        input=payload,
        stdout=None,
        stderr=subprocess.DEVNULL,
        env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        check=False,
    )

    if result.returncode != 0:
        raise ServiceError("internal_error")
