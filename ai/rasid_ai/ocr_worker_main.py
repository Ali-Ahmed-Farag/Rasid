"""Execute local OCR with resource limits and sanitized failures."""

import sys

from rasid_ai.errors import ServiceError

from rasid_ai.ocr_resources import apply_resource_limits


def main():
    try:
        media_type = sys.argv[1]
        max_bytes, max_side, max_pixels, memory, cpu = map(
            int, sys.argv[2:]
        )

        apply_resource_limits(
            memory_bytes=memory, cpu_seconds=cpu
        )

        from rasid_ai.image_validation import ImageLimits
        from rasid_ai.ocr_worker import recognize_image

        limits = ImageLimits(max_bytes, max_side, max_pixels)
        data = sys.stdin.buffer.read(max_bytes + 1)
        recognize_image(
            data, media_type=media_type, limits=limits
        )
        return 0
    except ServiceError as error:
        return {
            "file_too_large": 10,
            "unsupported_media_type": 11,
            "image_unsupported": 12,
        }.get(error.code, 1)
    except Exception:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
