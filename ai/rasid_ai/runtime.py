"""Initialize the explicitly selected offline integration runtime."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from rasid_ai.app import HealthResponse
from rasid_ai.component_counters import ComponentCounters
from rasid_ai.component_context import ComponentCountersMiddleware
from rasid_ai.errors import install_error_handlers
from rasid_ai.logging_config import create_request_logger
from rasid_ai.request_context import resolve_request_id
from rasid_ai.request_observability import RequestObservabilityMiddleware
from rasid_ai.settings import load_settings
from rasid_ai.shared_pii import initialize_shared_pii
from rasid_ai.operational_counters import RequestCounters
from rasid_ai.response_contract import (
    ResponseContract,
    BilingualDraftResponseContract,
)
from rasid_ai.text_route import install_text_route
from rasid_ai.link_route import install_link_route
from rasid_ai.image_route import install_image_route
from rasid_ai.offline_executors import build_offline_executors


class RuntimeConfigurationError(RuntimeError):
    """Reject unsupported or incomplete runtime configurations."""


def create_runtime_app(
    *, text_executor=None, link_executor=None, image_executor=None,
    enable_offline_adapters=False,
) -> FastAPI:
    """Create an isolated integration application without external providers."""
    mode = os.environ.get("RASID_AI_RUNTIME_MODE")

    local_models = mode in (
        "local-model-integration",
        "local-model-bilingual-draft",
    )

    if mode not in (
        "offline-integration",
        "offline-bilingual-draft",
        "local-model-integration",
        "local-model-bilingual-draft",
    ):
        raise RuntimeConfigurationError(
            "An explicitly supported runtime mode is required."
        )

    settings = load_settings()

    if not settings.ai_service_key:
        raise RuntimeConfigurationError(
            "Service authentication must be configured."
        )

    version = f"0.1.0-{mode}"

    @asynccontextmanager
    async def lifespan(app):
        app.state.initialized_models = None
        app.state.embeddings_config = None

        try:
            if local_models:
                from rasid_ai.embeddings_config import (
                    load_embeddings_config,
                    verify_vector_size,
                )
                from rasid_ai.model_startup import initialize_models
                from rasid_ai.model_service import probe_ocr_assets
                from rasid_ai.bge_m3_adapter import create_bge_m3_encoder

                config = load_embeddings_config(
                    Path(os.environ["RASID_MODEL_CONFIG_PATH"])
                )

                models = initialize_models(
                    config,
                    manifest_path=Path(
                        os.environ["RASID_MODEL_MANIFEST_PATH"]
                    ),
                    model_root=Path("/models"),
                    ocr_path=Path("/models/ocr/tessdata"),
                    embedding_factory=create_bge_m3_encoder,
                    ocr_probe=probe_ocr_assets,
                )

                verify_vector_size(
                    config, models.runtime.actual_vector_size
                )

                app.state.embeddings_config = config
                app.state.initialized_models = models

            yield

        finally:
            app.state.initialized_models = None
            app.state.embeddings_config = None

    app = FastAPI(
        title="Rasid AI Offline Integration",
        version=version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )

    app.state.settings = settings
    app.state.runtime_mode = mode
    app.state.request_counters = RequestCounters()
    app.state.component_counters = ComponentCounters()

    logger = create_request_logger(version)
    app.state.shared_pii = None

    if settings.pii_patterns_path is not None:
        app.state.shared_pii = initialize_shared_pii(
            settings.pii_patterns_path,
            logger=logger,
        )

    install_error_handlers(app)

    app.add_middleware(
        RequestObservabilityMiddleware,
        logger=logger,
        trace_id_resolver=resolve_request_id,
        counters=app.state.request_counters,
    )

    app.add_middleware(
        ComponentCountersMiddleware,
        counters=app.state.component_counters,
    )

    @app.get("/v1/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            status="degraded",
            version=version,
            activeModel=(
                app.state.embeddings_config.model_slug
                if local_models
                else mode
            ),
        )

    root = Path(__file__).resolve().parents[1]

    if mode in (
        "offline-bilingual-draft",
        "local-model-bilingual-draft",
    ):
        contract = BilingualDraftResponseContract(
            root / "drafts/1.1.0-draft/openapi.yaml"
        )
    else:
        contract = ResponseContract(root / "openapi.yaml")

    if enable_offline_adapters:
        executors = build_offline_executors(
            contract=contract,
            token_limit=settings.llm_token_budget,
            scrubber=(
                app.state.shared_pii.scrub
                if app.state.shared_pii is not None
                else None
            ),
        )
        if text_executor is None:
            text_executor = executors.text
        if link_executor is None:
            link_executor = executors.link
        if image_executor is None:
            image_executor = executors.image

    install_text_route(
        app,
        contract=contract,
        service_key=settings.ai_service_key,
        executor=text_executor,
    )

    install_link_route(
        app,
        contract=contract,
        service_key=settings.ai_service_key,
        executor=link_executor,
    )

    install_image_route(
        app,
        contract=contract,
        service_key=settings.ai_service_key,
        executor=image_executor,
    )

    return app


def create_offline_runtime_app() -> FastAPI:
    """Enable local integration adapters for the service entrypoint."""
    return create_runtime_app(enable_offline_adapters=True)
