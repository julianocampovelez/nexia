"""Configuración global del proyecto Nexia.

Uso:
    from src.core.config import settings

    settings.environment    # variable global
    settings.api.host       # variable de API
    settings.api.port       # variable de API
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
    """Configuración global que agrupa todos los módulos."""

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
    """Retorna la instancia cacheada de configuración."""
    return Settings()


settings = get_settings()
