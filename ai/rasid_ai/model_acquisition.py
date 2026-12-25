"""Acquire pinned model assets through an explicit download adapter."""

import tempfile
from pathlib import Path
from collections.abc import Callable

from rasid_ai.asset_lock import exclusive_asset_lock
from rasid_ai.model_assets import ModelAsset
from rasid_ai.asset_integrity import (
    verify_asset_files,
    reject_symlink_ancestors,
)


class ModelAcquisitionError(RuntimeError):
    """Indicate unsuccessful model asset acquisition."""


def verify_snapshot(
    root: Path,
    expected: dict[str, str],
) -> None:
    """Reject undeclared files and verify declared asset digests."""

    verify_asset_files(root, expected)

    actual = set()

    for path in root.rglob("*"):
        if path.is_symlink():
            raise ModelAcquisitionError(
                "Symbolic links are forbidden."
            )

        if path.is_file():
            actual.add(path.relative_to(root).as_posix())
        elif not path.is_dir():
            raise ModelAcquisitionError(
                "Unsupported asset file type."
            )

    if actual != set(expected):
        raise ModelAcquisitionError(
            "Unexpected model asset files."
        )


def acquire_model(
    asset: ModelAsset,
    *,
    root: Path,
    expected: dict[str, str],
    downloader: Callable[[ModelAsset, Path], None],
) -> Path:
    """Verify a staged snapshot before publishing it.

    The caller must supply validated metadata, trusted checksums
    and an exclusively managed asset directory.
    """

    try:
        if root.is_symlink() or not root.is_dir():
            raise ModelAcquisitionError(
                "Invalid asset storage directory."
            )

        reject_symlink_ancestors(root)

        with exclusive_asset_lock(root):
            destination = root / (
                f"{asset.model_slug}-{asset.revision}"
            )

            if destination.exists() or destination.is_symlink():
                verify_snapshot(destination, expected)
                return destination

            with tempfile.TemporaryDirectory(
                prefix=".model-staging-",
                dir=root,
            ) as temporary:

                staging = Path(temporary) / "snapshot"
                staging.mkdir()

                downloader(asset, staging)

                verify_snapshot(staging, expected)

                if destination.exists() or destination.is_symlink():
                    raise ModelAcquisitionError(
                        "Asset destination already exists."
                    )

                staging.rename(destination)

            return destination

    except Exception:
        raise ModelAcquisitionError(
            "Model acquisition failed."
        ) from None
