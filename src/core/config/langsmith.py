"""Configuración específica de LangSmith/LangChain tracing.

Variables de entorno con prefijo LANGSMITH_.
"""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class LangSmithSettings(BaseSettings):
    """Configuración de LangSmith para observabilidad del agente."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="LANGSMITH_",
        extra="ignore",
    )

    api_key: SecretStr | None = None
    tracing: bool = False
    project: str = "NEXIA"
    endpoint: str = "https://api.smith.langchain.com"
