"""LLM configuration module.

Provides a provider-agnostic factory function to obtain a configured
LLM instance based on the application settings.
"""

from langchain_openai import ChatOpenAI

from src.core.config import settings


def get_llm():
    """Returns a configured LLM instance based on application settings.

    Reads configuration from settings.llm (sourced from environment variables):
        LLM_PROVIDER, LLM_MODEL, LLM_TEMPERATURE, LLM_API_KEY

    Returns:
        A configured chat model instance.

    Raises:
        ValueError: If API key is missing or the provider is not supported.
    """
    llm_cfg = settings.llm

    if not llm_cfg.api_key:
        raise ValueError(
            "LLM_API_KEY no está configurada. "
            "Agrega la variable de entorno LLM_API_KEY con tu clave de OpenAI."
        )

    if llm_cfg.provider == "openai":
        return ChatOpenAI(
            model=llm_cfg.model,
            temperature=llm_cfg.temperature,
            api_key=llm_cfg.api_key,
        )

    raise ValueError(f"Proveedor LLM no soportado: {llm_cfg.provider}")
