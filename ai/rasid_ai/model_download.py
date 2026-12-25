"""Download explicitly declared files from a pinned model revision."""

import re
import shutil
from pathlib import Path
from collections.abc import Callable

from rasid_ai.model_assets import ModelAsset


class ModelDownloadError(RuntimeError):
    """Indicate unsuccessful pinned model download."""


def download_pinned_files(
    asset: ModelAsset,
    destination: Path,
    *,
    filenames: tuple[str, ...],
    download_file: Callable,
) -> None:
    """Materialize selected model files through an injected Hub client."""

    try:
        if (
            type(asset.revision) is not str
            or re.fullmatch(r"[a-f0-9]{40}", asset.revision) is None
        ):
            raise ValueError("Invalid revision.")

        if (
            type(asset.model_id) is not str
            or re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9_-]*/"
                r"[A-Za-z0-9][A-Za-z0-9_-]*",
                asset.model_id,
            ) is None
        ):
            raise ValueError("Invalid model identity.")

        if (
            destination.is_symlink()
            or not destination.is_dir()
            or any(destination.iterdir())
        ):
            raise ValueError("Invalid staging directory.")

        if type(filenames) is not tuple or not filenames:
            raise ValueError("Explicit asset files are required.")

        for name in filenames:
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
                raise ValueError("Invalid asset path.")

        if len(set(filenames)) != len(filenames):
            raise ValueError("Duplicate asset files.")

        for name in filenames:
            cached = Path(download_file(
                repo_id=asset.model_id,
                revision=asset.revision,
                filename=name,
                repo_type="model",
                token=False,
                local_files_only=False,
                endpoint="https://huggingface.co",
            ))

            if not cached.is_file():
                raise ValueError("Downloaded asset is unavailable.")

            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)

            with cached.open("rb") as source:
                with target.open("xb") as output:
                    shutil.copyfileobj(
                        source, output, length=1024 * 1024
                    )

    except Exception:
        raise ModelDownloadError(
            "Pinned model download failed."
        ) from None
