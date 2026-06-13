"""LLM configuration module.

Provides a provider-agnostic factory function to obtain a configured
LLM instance. Supports per-node configuration via NodeConfig.
"""

from __future__ import annotations

from langchain_openai import ChatOpenAI

from src.agents.config.base import NodeConfig
from src.core.config import settings


def get_llm(node_config: NodeConfig | None = None):
    """Returns a configured LLM instance.

    If node_config is provided, uses per-node settings (model, provider, temperature).
    Otherwise falls back to global settings from environment variables.

    Args:
        node_config: Optional per-node configuration. When provided, overrides
            the global LLM settings for model, provider, and temperature.

    Returns:
        A configured chat model instance.

    Raises:
        ValueError: If API key is missing or the provider is not supported.
    """
    llm_cfg = settings.llm

    if not llm_cfg.api_key:
        raise ValueError(
            "LLM_API_KEY is not configured. "
            "Add the LLM_API_KEY environment variable with your OpenAI key."
        )

    # Use node-specific config if provided, otherwise global
    provider = node_config.provider if node_config else llm_cfg.provider
    model = node_config.model if node_config else llm_cfg.model
    temperature = node_config.temperature if node_config else llm_cfg.temperature

    if provider == "openai":
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            api_key=llm_cfg.api_key,
        )

    raise ValueError(f"Unsupported LLM provider: {provider}")
