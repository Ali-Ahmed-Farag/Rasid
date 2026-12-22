"""Validate and decode supported images before local OCR."""

from dataclasses import dataclass
from io import BytesIO

from PIL import Image

from rasid_ai.errors import ServiceError


@dataclass(frozen=True)
class ImageLimits:
    """Explicit caller-supplied limits; production approval is separate."""

    max_bytes: int
    max_side: int
    max_pixels: int

    def __post_init__(self):
        for value in (self.max_bytes, self.max_side, self.max_pixels):
            if type(value) is not int or value <= 0:
                raise ServiceError("internal_error")


MEDIA_FORMATS = {
    "image/jpeg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}


def _signature_format(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if (
        len(data) >= 12
        and data[:4] == b"RIFF"
        and data[8:12] == b"WEBP"
    ):
        return "WEBP"
    return None


def _check_header(image, expected_format, limits):
    if image.format != expected_format:
        raise ValueError("Unexpected image format.")

    width, height = image.size
    if (
        width <= 0
        or height <= 0
        or max(width, height) > limits.max_side
        or width * height > limits.max_pixels
    ):
        raise ValueError("Unsupported image dimensions.")

    if (
        getattr(image, "is_animated", False)
        or getattr(image, "n_frames", 1) != 1
    ):
        raise ValueError("Multiple image frames are unsupported.")


def decode_image(
    data: bytes,
    *,
    media_type: str,
    limits: ImageLimits,
) -> Image.Image:
    """Return a detached RGB image owned and closed by the caller.

    This function performs no OCR, network access, logging or file writes.
    The request reader must enforce max_bytes while reading the upload.
    Worker resource limits and cancellation belong to the OCR adapter.
    """
    if type(limits) is not ImageLimits:
        raise ServiceError("internal_error")
    if type(data) is not bytes:
        raise ServiceError("image_unsupported")
    if len(data) > limits.max_bytes:
        raise ServiceError("file_too_large")

    expected_format = (
        MEDIA_FORMATS.get(media_type)
        if isinstance(media_type, str)
        else None
    )
    if (
        expected_format is None
        or _signature_format(data) != expected_format
    ):
        raise ServiceError("unsupported_media_type")

    result = None
    failed = False
    try:
        with Image.open(
            BytesIO(data), formats=[expected_format]
        ) as image:
            _check_header(image, expected_format, limits)
            image.verify()

        # Verification does not decode pixels; reopen and force decoding.
        with Image.open(
            BytesIO(data), formats=[expected_format]
        ) as image:
            _check_header(image, expected_format, limits)
            image.load()
            result = image.convert("RGB")
            result.info.clear()
    except Exception:
        failed = True

    if failed:
        if result is not None:
            result.close()
        raise ServiceError("image_unsupported") from None

    return result
