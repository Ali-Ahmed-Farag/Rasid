"""Read service environment settings without logging their values."""

import os
from collections.abc import Mapping
from dataclasses import dataclass


class SettingsError(ValueError):
    """Indicate invalid settings without exposing supplied values."""


@dataclass(frozen=True, repr=False)
class Settings:
    llm_provider: str | None
    llm_model: str | None
    llm_api_key: str | None
    ai_service_key: str | None
    qdrant_url: str | None
    pii_patterns_path: str | None
    factcheck_api_key: str | None
    urlhaus_auth_key: str | None
    threatfeed_dir: str | None
    llm_token_budget: int
    llm_max_retries: int

    def __repr__(self) -> str:
        return "<Settings values redacted>"


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    """Read injected environment variables without choosing providers.

    Missing optional values remain None. Loading settings does not establish
    runtime readiness or validate provider credentials.
    """
    source = os.environ if environ is None else environ

    def optional(name: str) -> str | None:
        value = source.get(name)
        return value if value and value.strip() else None

    def integer(name: str, default: int) -> int:
        value = optional(name)
        if value is None:
            return default
        try:
            return int(value)
        except (ValueError, TypeError):
            raise SettingsError(f"{name} must be an integer.") from None

    token_budget = integer("RASID_LLM_TOKEN_BUDGET", 6000)
    max_retries = integer("RASID_LLM_MAX_RETRIES", 1)

    if token_budget <= 0:
        raise SettingsError("RASID_LLM_TOKEN_BUDGET must be positive.")
    if max_retries not in (0, 1):
        raise SettingsError("RASID_LLM_MAX_RETRIES must be zero or one.")

    return Settings(
        llm_provider=optional("RASID_LLM_PROVIDER"),
        llm_model=optional("RASID_LLM_MODEL"),
        llm_api_key=optional("RASID_LLM_API_KEY"),
        ai_service_key=optional("RASID_AI_SERVICE_KEY"),
        qdrant_url=optional("RASID_QDRANT_URL"),
        pii_patterns_path=optional("RASID_PII_PATTERNS_PATH"),
        factcheck_api_key=optional("RASID_FACTCHECK_API_KEY"),
        urlhaus_auth_key=optional("RASID_URLHAUS_AUTH_KEY"),
        threatfeed_dir=optional("RASID_THREATFEED_DIR"),
        llm_token_budget=token_budget,
        llm_max_retries=max_retries,
    )
