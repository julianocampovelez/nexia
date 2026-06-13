"""Agent module configuration.

Environment variables with prefix AGENTS_.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class AgentsSettings(BaseSettings):
    """Infrastructure configuration for agents."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="AGENTS_",
        extra="ignore",
    )

    checkpoints_db_path: str = "checkpoints.db"
