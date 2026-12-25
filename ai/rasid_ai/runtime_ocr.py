"""Connect bounded image uploads to isolated local OCR."""

from rasid_ai.errors import ServiceError
from rasid_ai.image_upload import IMAGE_LIMITS, ImageUpload
from rasid_ai.ocr_adapter import extract_ocr_text


async def runtime_ocr(image, *, timeout_seconds):
    """Run local Arabic and English OCR with explicit resource limits."""
    if type(image) is not ImageUpload:
        raise ServiceError("internal_error")

    return await extract_ocr_text(
        image.data,
        media_type=image.media_type,
        limits=IMAGE_LIMITS,
        memory_bytes=512 * 1024 * 1024,
        cpu_seconds=10,
        timeout_seconds=min(timeout_seconds, 15),
        max_output_bytes=262144,
    )
