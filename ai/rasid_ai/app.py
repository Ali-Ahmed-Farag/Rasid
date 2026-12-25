"""Create the Rasid AI application with explicit runtime dependencies."""

import logging
from uuid import UUID
from collections.abc import Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel
from typing import Literal

from rasid_ai.request_observability import RequestObservabilityMiddleware
from rasid_ai.errors import install_error_handlers
from rasid_ai.operational_counters import RequestCounters
from rasid_ai.logging_config import create_request_logger
from rasid_ai.request_context import resolve_request_id

from rasid_ai.embeddings_config import (
    EmbeddingsConfig,
    load_embeddings_config,
    verify_vector_size,
)


@dataclass
class RuntimeState:
    """Track initialized dependencies without retaining scan content."""

    actual_vector_size: int
    embeddings_available: bool = False
    qdrant_available: bool = False
    provider_available: bool = False
    ocr_available: bool = False

    @property
    def healthy(self) -> bool:
        return all((
            self.embeddings_available,
            self.qdrant_available,
            self.provider_available,
            self.ocr_available,
        ))


class HealthResponse(BaseModel):
    """Expose the established health response fields."""

    status: Literal["ok", "degraded"]
    version: str
    activeModel: str


def create_app(
    config_path: Path,
    runtime_loader: Callable[[EmbeddingsConfig], RuntimeState],
    *,
    version: str,
    request_logger: logging.Logger | None = None,
    trace_id_resolver: Callable[[str | None], UUID] | None = None,
    request_counters: RequestCounters | None = None,
    initialized_models_loader: Callable | None = None,
) -> FastAPI:
    """Build the service using an explicit model/runtime loader.

    The loader must obtain actual dimensions from initialized assets.
    It must not copy vectorSize from configuration as a substitute.
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        config = load_embeddings_config(config_path)
        initialized_models = None

        if initialized_models_loader is not None:
            initialized_models = initialized_models_loader(config)
            runtime = initialized_models.runtime
        else:
            runtime = runtime_loader(config)

        verify_vector_size(config, runtime.actual_vector_size)

        app.state.embeddings_config = config
        app.state.runtime = runtime
        app.state.initialized_models = initialized_models

        try:
            yield
        finally:
            app.state.initialized_models = None
            app.state.runtime = None

    app = FastAPI(
        title="Rasid AI Service",
        version=version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    install_error_handlers(app)

    if request_logger is None:
        request_logger = create_request_logger(version)
    if trace_id_resolver is None:
        trace_id_resolver = resolve_request_id

    app.add_middleware(
        RequestObservabilityMiddleware,
        logger=request_logger,
        trace_id_resolver=trace_id_resolver,
        counters=request_counters,
    )

    @app.get("/v1/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        config = app.state.embeddings_config
        runtime = app.state.runtime
        return HealthResponse(
            status="ok" if runtime.healthy else "degraded",
            version=version,
            activeModel=config.model_slug,
        )

    return app
