"""Start the Rasid AI HTTP service."""

import os

import uvicorn

from rasid_ai.logging_config import build_logging_config


def main() -> None:
    mode = os.environ.get("RASID_AI_RUNTIME_MODE")
    if mode not in (
        "offline-integration",
        "offline-bilingual-draft",
        "local-model-integration",
        "local-model-bilingual-draft",
    ):
        mode = "invalid-runtime-mode"

    uvicorn.run(
        "rasid_ai.runtime:create_offline_runtime_app",
        factory=True,
        host="0.0.0.0",
        port=8000,
        workers=1,
        access_log=False,
        log_config=build_logging_config(
            f"0.1.0-{mode}"
        ),
    )


if __name__ == "__main__":
    main()
