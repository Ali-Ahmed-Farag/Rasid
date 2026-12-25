"""Candidate application factory for verified local models."""

import os
import subprocess
from pathlib import Path

from rasid_ai.app import create_app
from rasid_ai.bge_m3_adapter import create_bge_m3_encoder
from rasid_ai.model_startup import initialize_models


def probe_ocr_assets(path: Path) -> bool:
    """Verify that the local OCR engine discovers both languages."""

    try:
        environment = os.environ.copy()
        environment["TESSDATA_PREFIX"] = str(path)

        result = subprocess.run(
            ["tesseract", "--list-langs"],
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=True,
            text=True,
        )

        languages = {
            line.strip()
            for line in result.stdout.splitlines()
        }

        return {"ara", "eng"}.issubset(languages)

    except Exception:
        return False


def create_model_service(
    *,
    config_path: Path,
    manifest_path: Path,
    model_root: Path,
    ocr_path: Path,
    version: str,
):
    """Create a candidate health service with retained local models."""

    def load_models(config):
        return initialize_models(
            config,
            manifest_path=manifest_path,
            model_root=model_root,
            ocr_path=ocr_path,
            embedding_factory=create_bge_m3_encoder,
            ocr_probe=probe_ocr_assets,
        )

    def unused_runtime_loader(config):
        raise RuntimeError("Model loader is required.")

    return create_app(
        config_path=config_path,
        runtime_loader=unused_runtime_loader,
        initialized_models_loader=load_models,
        version=version,
    )
