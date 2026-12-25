import base64
import json
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

font = ImageFont.truetype(
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 48
)

cases = [
    ("english", "Rasid local OCR test", "ltr"),
    ("arabic", "اختبار قراءة النص العربي", "rtl"),
    ("mixed", "Rasid اختبار", "ltr"),
    ("blank", "", "ltr"),
]

fixtures = []

for name, text, direction in cases:
    with Image.new("RGB", (1200, 300), "white") as image:
        if text:
            ImageDraw.Draw(image).text(
                (40, 45),
                text,
                font=font,
                fill="black",
                direction=direction,
            )

        with BytesIO() as buffer:
            image.save(buffer, format="PNG")
            fixtures.append({
                "name": name,
                "expected": text,
                "data": base64.b64encode(
                    buffer.getvalue()
                ).decode("ascii"),
            })

print(json.dumps(fixtures, ensure_ascii=False))
