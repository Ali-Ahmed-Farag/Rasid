"""Define bounded, request-local image uploads."""

from dataclasses import dataclass

from rasid_ai.image_validation import ImageLimits


IMAGE_LIMITS = ImageLimits(
    max_bytes=10 * 1024 * 1024,
    max_side=4096,
    max_pixels=16_000_000,
)

MAX_MULTIPART_OVERHEAD = 64 * 1024
MAX_MULTIPART_BYTES = (
    IMAGE_LIMITS.max_bytes + MAX_MULTIPART_OVERHEAD
)


@dataclass(frozen=True, repr=False)
class ImageUpload:
    """Hold request-local image bytes without exposing their content."""

    data: bytes
    media_type: str

    def __repr__(self):
        return "<ImageUpload content redacted>"
