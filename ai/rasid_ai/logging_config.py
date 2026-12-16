"""Configure content-free service and server logging."""

import logging.config
from typing import Any


def build_logging_config(version: str) -> dict[str, Any]:
    """Build a logging configuration using trusted release metadata."""
    return {
        "version": 1,
        "disable_existing_loggers": True,
        "formatters": {
            "metadata": {
                "()": "rasid_ai.logging_policy.RequestMetadataFormatter",
                "version": version,
            },
        },
        "handlers": {
            "metadata": {
                "class": "logging.StreamHandler",
                "formatter": "metadata",
                "stream": "ext://sys.stdout",
            },
            "discard": {
                "class": "logging.NullHandler",
            },
        },
        "loggers": {
            "rasid-ai.requests": {
                "handlers": ["metadata"],
                "level": "INFO",
                "propagate": False,
            },
            "uvicorn": {
                "handlers": ["metadata"],
                "level": "INFO",
                "propagate": False,
            },
            "uvicorn.error": {
                "handlers": ["metadata"],
                "level": "INFO",
                "propagate": False,
            },
            "uvicorn.access": {
                "handlers": ["discard"],
                "level": "INFO",
                "propagate": False,
            },
            "httpx": {
                "handlers": ["metadata"],
                "level": "WARNING",
                "propagate": False,
            },
            "httpcore": {
                "handlers": ["metadata"],
                "level": "WARNING",
                "propagate": False,
            },
        },
        "root": {
            "handlers": ["metadata"],
            "level": "WARNING",
        },
    }


def configure_logging(version: str) -> None:
    """Install the service logging configuration before runtime startup."""
    logging.config.dictConfig(build_logging_config(version))


def create_request_logger(version: str) -> logging.Logger:
    """Create an application-owned logger with content-free formatting."""
    import sys

    from rasid_ai.logging_policy import RequestMetadataFormatter

    logger = logging.Logger("rasid-ai.requests", level=logging.INFO)
    logger.propagate = False
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(RequestMetadataFormatter(version))
    logger.addHandler(handler)
    return logger
