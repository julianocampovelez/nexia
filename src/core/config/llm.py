"""LLM module configuration.

Environment variables with prefix LLM_.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class LlmSettings(BaseSettings):
    """Language model provider configuration."""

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
