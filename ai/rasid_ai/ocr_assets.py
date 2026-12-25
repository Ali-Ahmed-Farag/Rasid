"""Validate local Arabic and English OCR model assets."""

from pathlib import Path

from rasid_ai.model_acquisition import verify_snapshot


OCR_LANGUAGES = ("ara", "eng")

OCR_REQUIRED_FILES = frozenset(
    f"{language}.traineddata"
    for language in OCR_LANGUAGES
)


class OcrAssetError(RuntimeError):
    """Reject missing or incompatible OCR model assets."""


def verify_ocr_assets(
    root: Path,
    expected: dict[str, str],
) -> Path:
    """Verify the complete required OCR language inventory."""

    try:
        if (
            type(expected) is not dict
            or set(expected) != OCR_REQUIRED_FILES
        ):
            raise ValueError(
                "Arabic and English OCR assets are required."
            )

        verify_snapshot(root, expected)

        for filename in OCR_REQUIRED_FILES:
            if (root / filename).stat().st_size <= 0:
                raise ValueError("Empty OCR model asset.")

        return root.resolve()

    except Exception:
        raise OcrAssetError(
            "OCR asset verification failed."
        ) from None
