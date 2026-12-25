"""Initialize pinned local OCR assets from verified packages."""

import argparse
import shutil
import subprocess
import tempfile
import sys

from pathlib import Path

from rasid_ai.asset_lock import exclusive_asset_lock
from rasid_ai.ocr_assets import verify_ocr_assets


OCR_PACKAGE_VERSIONS = {
    "tesseract-ocr-ara": "1:4.1.0-2",
    "tesseract-ocr-eng": "1:4.1.0-2",
}

OCR_CHECKSUMS = {
    "ara.traineddata":
        "e3206d3dc87fd50c24a0fb9f01838615911d25168f4e64415244b67d2bb3e729",
    "eng.traineddata":
        "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
}

OCR_SOURCE = Path(
    "/usr/share/tesseract-ocr/5/tessdata"
)


class OcrInitializationError(RuntimeError):
    """Indicate unsuccessful OCR asset initialization."""


def verify_package_versions():
    for package, expected in OCR_PACKAGE_VERSIONS.items():
        actual = subprocess.check_output(
            ["dpkg-query", "-W", "-f=${Version}", package],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()

        if actual != expected:
            raise OcrInitializationError(
                "Unexpected OCR package version."
            )


def initialize_ocr_assets(
    root: Path,
    *,
    source: Path = OCR_SOURCE,
) -> Path:
    """Publish verified assets under an exclusively managed root."""

    try:
        if root.is_symlink() or not root.is_dir():
            raise ValueError("Invalid asset root.")

        with exclusive_asset_lock(root):
            destination = root / "tessdata"

            if destination.exists() or destination.is_symlink():
                return verify_ocr_assets(
                    destination, OCR_CHECKSUMS
                )

            with tempfile.TemporaryDirectory(
                prefix=".ocr-staging-",
                dir=root,
            ) as temporary:

                staging = Path(temporary) / "tessdata"
                staging.mkdir()

                for filename in OCR_CHECKSUMS:
                    original = source / filename

                    if original.is_symlink() or not original.is_file():
                        raise ValueError("Invalid OCR source asset.")

                    target = staging / filename
                    shutil.copyfile(original, target)
                    target.chmod(0o444)

                verify_ocr_assets(staging, OCR_CHECKSUMS)

                if destination.exists() or destination.is_symlink():
                    raise ValueError("OCR destination already exists.")

                staging.rename(destination)
                destination.chmod(0o555)

            return verify_ocr_assets(
                destination, OCR_CHECKSUMS
            )

    except Exception:
        raise OcrInitializationError(
            "OCR asset initialization failed."
        ) from None


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Initialize pinned bilingual OCR assets."
    )
    parser.add_argument(
        "--root", required=True, type=Path
    )
    args = parser.parse_args(argv)

    try:
        verify_package_versions()
        initialize_ocr_assets(args.root)

        print("Arabic and English OCR assets verified.")
        return 0

    except Exception:
        print(
            "OCR asset preparation failed.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
