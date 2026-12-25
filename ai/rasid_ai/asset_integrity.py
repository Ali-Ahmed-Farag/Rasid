"""Verify local model files against trusted SHA-256 metadata."""

import hashlib
import re
from pathlib import Path, PurePosixPath


class AssetIntegrityError(ValueError):
    """Reject missing, unsafe or modified model assets."""


def reject_symlink_ancestors(path: Path) -> None:
    """Reject symbolic links in a trusted local asset path."""
    absolute = path.absolute()

    if ".." in absolute.parts:
        raise AssetIntegrityError("Unsafe asset path.")

    for component in (absolute, *absolute.parents):
        if component.is_symlink():
            raise AssetIntegrityError("Symbolic links are forbidden.")


def sha256_file(path: Path) -> str:
    """Calculate a file digest using bounded memory."""
    digest = hashlib.sha256()

    try:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    except OSError:
        raise AssetIntegrityError(
            "Model asset could not be read."
        ) from None

    return digest.hexdigest()


def verify_asset_files(
    root: Path,
    expected: dict[str, str],
) -> None:
    """Verify declared regular files without modifying assets."""

    if type(expected) is not dict or not expected:
        raise AssetIntegrityError(
            "Asset integrity metadata is required."
        )

    if root.is_symlink() or not root.is_dir():
        raise AssetIntegrityError(
            "Invalid model asset directory."
        )

    reject_symlink_ancestors(root)
    root = root.resolve()

    for name, checksum in expected.items():

        if (
            type(name) is not str
            or not name
            or "\\" in name
            or "\x00" in name
            or any(
                part in ("", ".", "..")
                for part in name.split("/")
            )
        ):
            raise AssetIntegrityError(
                "Invalid asset file path."
            )

        relative = PurePosixPath(name)

        if relative.is_absolute():
            raise AssetIntegrityError(
                "Absolute asset paths are forbidden."
            )

        if (
            type(checksum) is not str
            or re.fullmatch(r"[a-f0-9]{64}", checksum) is None
        ):
            raise AssetIntegrityError(
                "Invalid asset checksum."
            )

        target = root

        for part in relative.parts:
            target = target / part

            if target.is_symlink():
                raise AssetIntegrityError(
                    "Symbolic links are forbidden."
                )

        if (
            not target.resolve().is_relative_to(root)
            or not target.is_file()
        ):
            raise AssetIntegrityError(
                "Required model asset is unavailable."
            )

        if target.stat().st_nlink != 1:
            raise AssetIntegrityError("Hardlinked assets are forbidden.")

        if sha256_file(target) != checksum:
            raise AssetIntegrityError(
                "Model asset checksum mismatch."
            )
