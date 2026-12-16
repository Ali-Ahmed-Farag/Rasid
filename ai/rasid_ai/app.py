"""Create the Rasid AI application with explicit runtime dependencies."""

from collections.abc import Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel
from typing import Literal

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
) -> FastAPI:
    """Build the service using an explicit model/runtime loader.

    The loader must obtain actual dimensions from initialized assets.
    It must not copy vectorSize from configuration as a substitute.
    """

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        config = load_embeddings_config(config_path)
        runtime = runtime_loader(config)
        verify_vector_size(config, runtime.actual_vector_size)
        app.state.embeddings_config = config
        app.state.runtime = runtime
        yield

    app = FastAPI(
        title="Rasid AI Service",
        version=version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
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
