"""Configuración específica del módulo LLM.

Variables de entorno con prefijo LLM_.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class LlmSettings(BaseSettings):
    """Configuración del proveedor de modelos de lenguaje."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="LLM_",
        extra="ignore",
    )

    provider: str = "openai"
    model: str = "gpt-4o-mini"
    temperature: float = 0.7
    api_key: str = ""
