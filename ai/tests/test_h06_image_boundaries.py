"""Verify the provisional H-06 image limits using real images."""

import unittest
from io import BytesIO
from unittest.mock import patch

from PIL import Image
from PIL.PngImagePlugin import PngInfo

from rasid_ai.errors import ServiceError
from rasid_ai.image_upload import IMAGE_LIMITS
from rasid_ai.image_validation import decode_image


class H06ImageBoundaryTests(unittest.TestCase):

    @staticmethod
    def make_image(size, fmt="PNG", **options):
        with Image.new("RGB", size, "white") as image:
            with BytesIO() as buffer:
                image.save(buffer, format=fmt, **options)
                return buffer.getvalue()

    def decode(self, data, media_type="image/png"):
        return decode_image(
            data,
            media_type=media_type,
            limits=IMAGE_LIMITS,
        )

    def assert_rejected(self, data, code, media_type="image/png"):
        with self.assertRaises(ServiceError) as caught:
            with self.decode(data, media_type):
                self.fail("Unexpected successful image decoding")

        self.assertEqual(caught.exception.code, code)

    def test_provisional_limits(self):
        self.assertEqual(IMAGE_LIMITS.max_bytes, 10 * 1024 * 1024)
        self.assertEqual(IMAGE_LIMITS.max_side, 4096)
        self.assertEqual(IMAGE_LIMITS.max_pixels, 16_000_000)

    def test_exact_upload_byte_limit(self):
        data = self.make_image((32, 32))
        padded = data + b"\x00" * (
            IMAGE_LIMITS.max_bytes - len(data)
        )

        self.assertEqual(len(padded), IMAGE_LIMITS.max_bytes)

        with self.decode(padded) as image:
            self.assertEqual(image.size, (32, 32))

    def test_upload_limit_plus_one(self):
        data = self.make_image((32, 32))
        padded = data + b"\x00" * (
            IMAGE_LIMITS.max_bytes + 1 - len(data)
        )

        self.assertEqual(
            len(padded), IMAGE_LIMITS.max_bytes + 1
        )

        with patch("rasid_ai.image_validation.Image.open") as opened:
            self.assert_rejected(padded, "file_too_large")
            opened.assert_not_called()

    def test_exact_longest_side(self):
        for size in ((4096, 16), (16, 4096)):
            with self.subTest(size=size):
                with self.decode(self.make_image(size)) as image:
                    self.assertEqual(image.size, size)

    def test_longest_side_plus_one(self):
        for size in ((4097, 16), (16, 4097)):
            with self.subTest(size=size):
                self.assert_rejected(
                    self.make_image(size),
                    "image_unsupported",
                )

    def test_exact_pixel_limit(self):
        size = (4000, 4000)
        self.assertEqual(size[0] * size[1], 16_000_000)

        with self.decode(self.make_image(size)) as image:
            self.assertEqual(image.size, size)
            self.assertEqual(image.mode, "RGB")

    def test_pixel_limit_exceeded_with_valid_sides(self):
        size = (4000, 4001)

        self.assertGreater(
            size[0] * size[1], IMAGE_LIMITS.max_pixels
        )
        self.assertLessEqual(max(size), IMAGE_LIMITS.max_side)

        self.assert_rejected(
            self.make_image(size),
            "image_unsupported",
        )

    def test_maximum_square_exceeds_pixel_limit(self):
        self.assert_rejected(
            self.make_image((4096, 4096)),
            "image_unsupported",
        )

    def test_supported_static_formats(self):
        for fmt, media_type in (
            ("JPEG", "image/jpeg"),
            ("PNG", "image/png"),
            ("WEBP", "image/webp"),
        ):
            with self.subTest(format=fmt):
                data = self.make_image((64, 32), fmt)

                with self.decode(data, media_type) as image:
                    self.assertEqual(image.size, (64, 32))
                    self.assertEqual(image.mode, "RGB")

    def test_png_metadata_removed(self):
        metadata = PngInfo()
        metadata.add_text(
            "Comment", "SYNTHETIC_PRIVATE_METADATA"
        )

        data = self.make_image(
            (64, 32), pnginfo=metadata
        )

        with Image.open(BytesIO(data)) as original:
            self.assertEqual(
                original.info["Comment"],
                "SYNTHETIC_PRIVATE_METADATA",
            )

        with self.decode(data) as image:
            self.assertEqual(image.info, {})
            self.assertEqual(image.mode, "RGB")

    def test_jpeg_exif_removed(self):
        exif = Image.Exif()
        exif[270] = "SYNTHETIC_PRIVATE_METADATA"

        data = self.make_image(
            (64, 32), "JPEG", exif=exif
        )

        with Image.open(BytesIO(data)) as original:
            self.assertEqual(
                original.getexif()[270],
                "SYNTHETIC_PRIVATE_METADATA",
            )

        with self.decode(data, "image/jpeg") as image:
            self.assertEqual(image.info, {})
            self.assertEqual(len(image.getexif()), 0)


if __name__ == "__main__":
    unittest.main()
