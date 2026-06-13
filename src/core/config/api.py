"""API module configuration (FastAPI).

Environment variables with prefix API_.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class ApiSettings(BaseSettings):
    """FastAPI server configuration."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="API_",
        extra="ignore",
    )

    host: str = "0.0.0.0"
    port: int = 8000
    reload: bool = True
    version: str = "0.1.0"


@lru_cache
def get_api_settings() -> ApiSettings:
    """Returns the cached API configuration instance."""
    return ApiSettings()
