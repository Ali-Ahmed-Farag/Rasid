"""Validate and acquire explicitly pinned embedding assets."""

import argparse
import json
import re
import sys
from pathlib import Path

from rasid_ai.embeddings_config import load_embeddings_config
from rasid_ai.model_assets import validate_model_asset
from rasid_ai.model_acquisition import acquire_model
from rasid_ai.model_download import download_pinned_files

from rasid_ai.ocr_initialization import (
    initialize_ocr_assets,
    verify_package_versions,
)
from rasid_ai.model_acquisition import verify_snapshot
from rasid_ai.asset_integrity import reject_symlink_ancestors



def unique_object(pairs):
    """Reject duplicate JSON keys."""
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate metadata key.")
        result[key] = value

    return result


def load_manifest(path, config):
    """Read internal asset metadata and trusted file digests."""
    max_manifest_bytes = 1024 * 1024

    if path.is_symlink() or not path.is_file():
        raise ValueError("Invalid asset manifest.")

    reject_symlink_ancestors(path)

    with path.open("rb") as stream:
        payload = stream.read(max_manifest_bytes + 1)

    if len(payload) > max_manifest_bytes:
        raise ValueError("Asset manifest exceeds size limit.")

    document = json.loads(
        payload.decode("utf-8"),
        object_pairs_hook=unique_object,
    )

    if type(document) is not dict or set(document) != {
        "asset", "files"
    }:
        raise ValueError("Invalid asset manifest.")

    asset = validate_model_asset(document["asset"], config)
    files = document["files"]

    if type(files) is not dict or not files:
        raise ValueError("File digests are required.")

    for name, digest in files.items():
        if (
            not name
            or "\\" in name
            or "\x00" in name
            or any(
                part in ("", ".", "..")
                for part in name.split("/")
            )
        ):
            raise ValueError("Invalid asset path.")

        if (
            type(digest) is not str
            or re.fullmatch(r"[a-f0-9]{64}", digest) is None
        ):
            raise ValueError("Invalid asset digest.")

    return asset, files


def main(argv=None, *, download_file=None):
    parser = argparse.ArgumentParser(
        description="Acquire pinned embedding model assets."
    )

    parser.add_argument(
        "--config", required=True, type=Path
    )
    parser.add_argument(
        "--manifest", required=True, type=Path
    )
    parser.add_argument(
        "--root", required=True, type=Path
    )

    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--validate-only", action="store_true")
    mode.add_argument("--download", action="store_true")
    mode.add_argument("--verify-only", action="store_true")

    parser.add_argument(
        "--include-ocr", action="store_true"
    )


    args = parser.parse_args(argv)

    try:
        config = load_embeddings_config(args.config)
        asset, files = load_manifest(args.manifest, config)

        if args.validate_only:
            if args.include_ocr:
                raise ValueError("Invalid validation mode.")

            print("Model asset metadata validated.")
            return 0

        if args.root.is_symlink() or not args.root.is_dir():
            raise ValueError("Invalid model root.")

        if args.verify_only:
            snapshot = args.root / (
                f"{asset.model_slug}-{asset.revision}"
            )

            verify_snapshot(snapshot, files)

            if args.include_ocr:
                from rasid_ai.ocr_assets import verify_ocr_assets
                from rasid_ai.ocr_initialization import OCR_CHECKSUMS

                verify_ocr_assets(
                    args.root / "ocr" / "tessdata",
                    OCR_CHECKSUMS,
                )

            print("Local model assets verified.")
            return 0

        if args.include_ocr:
            verify_package_versions()

        if download_file is None:
            from huggingface_hub import hf_hub_download
            download_file = hf_hub_download

        def downloader(model, destination):
            download_pinned_files(
                model,
                destination,
                filenames=tuple(files),
                download_file=download_file,
            )

        acquire_model(
            asset,
            root=args.root,
            expected=files,
            downloader=downloader,
        )

        if args.include_ocr:
            ocr_root = args.root / "ocr"

            if ocr_root.is_symlink():
                raise ValueError("Invalid OCR root.")

            ocr_root.mkdir(exist_ok=True)

            initialize_ocr_assets(ocr_root)

            print("Arabic and English OCR assets verified.")

        print("Model assets acquired and verified.")
        return 0

    except Exception:
        print(
            "Model asset preparation failed.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
