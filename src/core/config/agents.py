"""Configuración específica del módulo de agentes.

Variables de entorno con prefijo AGENTS_.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class AgentsSettings(BaseSettings):
    """Configuración de infraestructura para los agentes."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="AGENTS_",
        extra="ignore",
    )

    checkpoints_db_path: str = "checkpoints.db"
