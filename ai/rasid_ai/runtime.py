"""Initialize the explicitly selected offline integration runtime."""

import os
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

    if mode not in ("offline-integration", "offline-bilingual-draft"):
        raise RuntimeConfigurationError(
            "An explicitly supported runtime mode is required."
        )

    settings = load_settings()

    if not settings.ai_service_key:
        raise RuntimeConfigurationError(
            "Service authentication must be configured."
        )

    version = f"0.1.0-{mode}"

    app = FastAPI(
        title="Rasid AI Offline Integration",
        version=version,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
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
            activeModel=mode,
        )

    root = Path(__file__).resolve().parents[1]

    if mode == "offline-bilingual-draft":
        contract = BilingualDraftResponseContract(
            root / "drafts/1.1.0-draft/openapi.yaml"
        )
    else:
        contract = ResponseContract(root / "openapi.yaml")

    if enable_offline_adapters:
        executors = build_offline_executors(
            contract=contract,
            token_limit=settings.llm_token_budget,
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
