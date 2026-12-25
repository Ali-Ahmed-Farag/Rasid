"""Exercise image admission and decoding with synthetic in-memory images."""

import unittest
from io import BytesIO
from unittest.mock import patch

from PIL import Image

from rasid_ai.errors import ServiceError
from rasid_ai.image_validation import ImageLimits, decode_image


class ImageValidationTests(unittest.TestCase):
    def setUp(self):
        self.limits = ImageLimits(
            max_bytes=10485760,
            max_side=4096,
            max_pixels=16000000,
        )

    def encoded(self, image_format="PNG", size=(12, 8)):
        output = BytesIO()
        with Image.new("RGB", size, "white") as image:
            image.save(output, format=image_format)
        return output.getvalue()

    def assert_rejected(self, code, data, media_type="image/png", limits=None):
        with self.assertRaises(ServiceError) as caught:
            decode_image(
                data,
                media_type=media_type,
                limits=self.limits if limits is None else limits,
            )
        self.assertEqual(caught.exception.code, code)

    def test_supported_formats_decode_to_rgb(self):
        for image_format, media_type in (
            ("JPEG", "image/jpeg"),
            ("PNG", "image/png"),
            ("WEBP", "image/webp"),
        ):
            with self.subTest(image_format=image_format):
                with decode_image(
                    self.encoded(image_format),
                    media_type=media_type,
                    limits=self.limits,
                ) as decoded:
                    self.assertEqual(decoded.mode, "RGB")
                    self.assertEqual(decoded.size, (12, 8))
                    self.assertEqual(decoded.info, {})
                    self.assertEqual(decoded.getpixel((0, 0)), (255, 255, 255))

    def test_exact_byte_limit_is_accepted(self):
        data = self.encoded()
        limits = ImageLimits(len(data), 4096, 16000000)
        with decode_image(
            data, media_type="image/png", limits=limits
        ) as decoded:
            self.assertEqual(decoded.size, (12, 8))

    def test_oversized_upload_is_rejected_before_decoder(self):
        data = self.encoded()
        with patch("rasid_ai.image_validation.Image.open") as opened:
            self.assert_rejected(
                "file_too_large",
                data,
                limits=ImageLimits(len(data) - 1, 4096, 16000000),
            )
        opened.assert_not_called()

    def test_unsupported_media_type_is_rejected_before_decoder(self):
        with patch("rasid_ai.image_validation.Image.open") as opened:
            self.assert_rejected(
                "unsupported_media_type",
                self.encoded(),
                media_type="image/gif",
            )
        opened.assert_not_called()

    def test_mismatched_magic_is_rejected_before_decoder(self):
        with patch("rasid_ai.image_validation.Image.open") as opened:
            self.assert_rejected(
                "unsupported_media_type",
                self.encoded(),
                media_type="image/jpeg",
            )
        opened.assert_not_called()

    def test_tiff_rejected_before_decoder(self):
        for mode in ("RGB", "I"):
            output = BytesIO()

            with Image.new(mode, (12, 8)) as image:
                image.save(output, format="TIFF")

            for media_type in (
                "image/tiff",
                "image/png",
                "image/jpeg",
                "image/webp",
            ):
                with self.subTest(
                    mode=mode,
                    media_type=media_type,
                ):
                    with patch(
                        "rasid_ai.image_validation.Image.open"
                    ) as opened:
                        self.assert_rejected(
                            "unsupported_media_type",
                            output.getvalue(),
                            media_type=media_type,
                        )

                    opened.assert_not_called()

    def test_unknown_magic_is_rejected(self):
        self.assert_rejected("unsupported_media_type", b"not an image")
        self.assert_rejected("unsupported_media_type", b"")

    def test_corrupt_supported_header_is_rejected(self):
        self.assert_rejected(
            "image_unsupported",
            b"\x89PNG\r\n\x1a\nprivate-test-sentinel",
        )

    def test_truncated_pixel_data_is_rejected(self):
        data = self.encoded()
        # Keep the PNG signature and IHDR, but omit image data.
        self.assert_rejected("image_unsupported", data[:33])

    def test_exact_dimension_limits_are_accepted(self):
        limits = ImageLimits(10485760, 12, 96)
        with decode_image(
            self.encoded(), media_type="image/png", limits=limits
        ) as decoded:
            self.assertEqual(decoded.size, (12, 8))

    def test_longest_side_limit_is_enforced(self):
        self.assert_rejected(
            "image_unsupported",
            self.encoded(),
            limits=ImageLimits(10485760, 11, 16000000),
        )

    def test_pixel_limit_is_enforced(self):
        self.assert_rejected(
            "image_unsupported",
            self.encoded(),
            limits=ImageLimits(10485760, 4096, 95),
        )

    def test_animated_png_and_webp_are_rejected(self):
        for image_format, media_type in (
            ("PNG", "image/png"),
            ("WEBP", "image/webp"),
        ):
            with self.subTest(image_format=image_format):
                output = BytesIO()
                with (
                    Image.new("RGB", (12, 8), "white") as first,
                    Image.new("RGB", (12, 8), "black") as second,
                ):
                    first.save(
                        output,
                        format=image_format,
                        save_all=True,
                        append_images=[second],
                        duration=100,
                        loop=0,
                    )
                self.assert_rejected(
                    "image_unsupported",
                    output.getvalue(),
                    media_type=media_type,
                )

    def test_invalid_limits_are_rejected(self):
        for invalid in (0, -1, True, 1.5, None, "4096"):
            for position in range(3):
                with self.subTest(value=invalid, position=position):
                    values = [10485760, 4096, 16000000]
                    values[position] = invalid
                    with self.assertRaises(ServiceError) as caught:
                        ImageLimits(*values)
                    self.assertEqual(caught.exception.code, "internal_error")

    def test_non_bytes_input_is_rejected(self):
        for data in (None, "private-test-sentinel", bytearray(b"image")):
            with self.subTest(input_type=type(data).__name__):
                self.assert_rejected("image_unsupported", data)

    def test_decoder_errors_are_sanitized(self):
        with patch(
            "rasid_ai.image_validation.Image.open",
            side_effect=RuntimeError("private-test-sentinel"),
        ):
            with self.assertRaises(ServiceError) as caught:
                decode_image(
                    self.encoded(),
                    media_type="image/png",
                    limits=self.limits,
                )
        self.assertEqual(caught.exception.code, "image_unsupported")
        self.assertNotIn("private-test-sentinel", str(caught.exception))
        self.assertIsNone(caught.exception.__context__)


if __name__ == "__main__":
    unittest.main()
