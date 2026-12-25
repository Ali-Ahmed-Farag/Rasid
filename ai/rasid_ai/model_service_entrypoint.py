"""Explicit candidate entrypoint for verified model startup."""

import os

from pathlib import Path

from rasid_ai.model_service import create_model_service


def create_application():
    """Load candidate models using explicit configuration paths."""

    return create_model_service(
        config_path=Path(
            os.environ["RASID_MODEL_CONFIG_PATH"]
        ),
        manifest_path=Path(
            os.environ["RASID_MODEL_MANIFEST_PATH"]
        ),
        model_root=Path("/models"),
        ocr_path=Path("/models/ocr/tessdata"),
        version="0.1.0-model-candidate",
    )
