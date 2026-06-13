"""Global project configuration for Nexia.

Usage:
    from src.core.config import settings

    settings.environment    # global variable
    settings.api.host       # API variable
    settings.api.port       # API variable
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from src.core.config.agents import AgentsSettings
from src.core.config.api import ApiSettings
from src.core.config.langsmith import LangSmithSettings
from src.core.config.llm import LlmSettings
from src.core.config.qdrant import QdrantSettings

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    """Global configuration that groups all module settings."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    debug: bool = True

    api: ApiSettings = ApiSettings()
    llm: LlmSettings = LlmSettings()
    agents: AgentsSettings = AgentsSettings()
    qdrant: QdrantSettings = QdrantSettings()
    langsmith: LangSmithSettings = LangSmithSettings()


@lru_cache
def get_settings() -> Settings:
    """Returns the cached configuration instance."""
    return Settings()


settings = get_settings()
