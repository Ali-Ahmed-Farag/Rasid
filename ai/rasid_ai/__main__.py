"""Start the Rasid AI HTTP service."""

import uvicorn

from rasid_ai.logging_config import build_logging_config


def main() -> None:
    uvicorn.run(
        "rasid_ai.runtime:create_offline_runtime_app",
        factory=True,
        host="0.0.0.0",
        port=8000,
        workers=1,
        access_log=False,
        log_config=build_logging_config(
            "0.1.0-offline-integration"
        ),
    )


if __name__ == "__main__":
    main()
