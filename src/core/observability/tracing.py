"""LangSmith tracing configuration.

Configures environment variables required by LangSmith/LangChain tracing
based on application settings. Call once at startup.
"""

import os

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


def configure_langsmith() -> None:
    """Habilite LangSmith cuando existan credenciales; de lo contrario, mantenga la ejecución local intacta."""
    langsmith = settings.langsmith

    enabled = bool(langsmith.tracing and langsmith.api_key)
    tracing_value = "true" if enabled else "false"

    os.environ["LANGSMITH_TRACING"] = tracing_value
    os.environ["LANGCHAIN_TRACING_V2"] = tracing_value
    os.environ["LANGSMITH_PROJECT"] = langsmith.project
    os.environ["LANGSMITH_ENDPOINT"] = langsmith.endpoint

    if langsmith.api_key:
        api_key = langsmith.api_key.get_secret_value()
        os.environ["LANGSMITH_API_KEY"] = api_key

    logger.info(
        "LangSmith configurado — enabled=%s, project=%s, endpoint=%s",
        enabled,
        langsmith.project,
        langsmith.endpoint,
    )
