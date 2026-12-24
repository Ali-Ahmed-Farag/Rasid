"""Read a bounded image upload without writing files to disk."""

import re

from python_multipart import MultipartParser
from python_multipart.multipart import parse_options_header
from starlette.requests import ClientDisconnect

from rasid_ai.errors import ServiceError
from rasid_ai.image_upload import (
    IMAGE_LIMITS,
    MAX_MULTIPART_BYTES,
    ImageUpload,
)
from rasid_ai.image_validation import MEDIA_FORMATS


class ImageMultipartReader:
    """Collect exactly one image file using bounded parser callbacks."""

    def __init__(self):
        self.data = bytearray()
        self.headers = {}
        self.field = bytearray()
        self.value = bytearray()
        self.parts = 0
        self.media_type = None
        self.part_complete = False
        self.complete = False

    def on_part_begin(self):
        self.parts += 1
        if self.parts != 1:
            raise ServiceError("validation_error")

    def on_header_field(self, data, start, end):
        self.field.extend(data[start:end])
        self.check_header_size()

    def on_header_value(self, data, start, end):
        self.value.extend(data[start:end])
        self.check_header_size()

    def check_header_size(self):
        if len(self.field) + len(self.value) > 4224:
            raise ServiceError("validation_error")

    def on_header_end(self):
        name = bytes(self.field).lower()
        if not name or name in self.headers:
            raise ServiceError("validation_error")

        if len(self.headers) >= 8:
            raise ServiceError("validation_error")

        self.headers[name] = bytes(self.value)
        self.field.clear()
        self.value.clear()

    def on_headers_finished(self):
        disposition, options = parse_options_header(
            self.headers.get(b"content-disposition")
        )

        if (
            disposition != b"form-data"
            or options.get(b"name") != b"file"
            or b"filename" not in options
        ):
            raise ServiceError("validation_error")

        media_type = self.headers.get(b"content-type", b"")

        try:
            media_type = media_type.decode("ascii").lower()
        except UnicodeError:
            raise ServiceError("unsupported_media_type") from None

        if media_type not in MEDIA_FORMATS:
            raise ServiceError("unsupported_media_type")

        self.media_type = media_type

    def on_part_data(self, data, start, end):
        if self.media_type is None:
            raise ServiceError("validation_error")

        if len(self.data) + end - start > IMAGE_LIMITS.max_bytes:
            raise ServiceError("file_too_large")

        self.data.extend(data[start:end])

    def on_part_end(self):
        self.part_complete = True

    def on_end(self):
        self.complete = True

    def callbacks(self):
        return {
            name: getattr(self, name)
            for name in (
                "on_part_begin",
                "on_header_field",
                "on_header_value",
                "on_header_end",
                "on_headers_finished",
                "on_part_data",
                "on_part_end",
                "on_end",
            )
        }

    def result(self):
        if (
            self.parts != 1
            or not self.complete
            or not self.part_complete
            or self.media_type is None
        ):
            raise ServiceError("validation_error")

        if not self.data:
            raise ServiceError("unsupported_media_type")

        return ImageUpload(bytes(self.data), self.media_type)


async def read_image_upload(request):
    """Enforce request and file limits while consuming the body."""
    content_types = request.headers.getlist("content-type")

    if len(content_types) != 1:
        raise ServiceError("unsupported_media_type")

    reader = ImageMultipartReader()

    try:
        media_type, options = parse_options_header(content_types[0])

        if media_type != b"multipart/form-data":
            raise ServiceError("unsupported_media_type")

        boundary = options.get(b"boundary")

        if (
            not boundary
            or not re.fullmatch(
                rb"[0-9A-Za-z'()+_,./:=?-]{1,70}", boundary
            )
        ):
            raise ServiceError("validation_error")

        lengths = request.headers.getlist("content-length")
        declared = None

        if lengths:
            if (
                len(lengths) != 1
                or not re.fullmatch(r"[0-9]{1,10}", lengths[0])
            ):
                raise ServiceError("validation_error")

            declared = int(lengths[0])

            if declared > MAX_MULTIPART_BYTES:
                raise ServiceError("file_too_large")

        parser = MultipartParser(
            boundary,
            reader.callbacks(),
            max_size=MAX_MULTIPART_BYTES,
        )

        received = 0

        async for chunk in request.stream():
            received += len(chunk)

            if received > MAX_MULTIPART_BYTES:
                raise ServiceError("file_too_large")

            if chunk and parser.write(chunk) != len(chunk):
                raise ServiceError("validation_error")

        if declared is not None and declared != received:
            raise ServiceError("validation_error")

        parser.finalize()
        return reader.result()

    except ServiceError:
        raise
    except (ClientDisconnect, ValueError, TypeError):
        raise ServiceError("validation_error") from None
    finally:
        reader.data.clear()
