"""Application lifespan handler — startup and shutdown hooks."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.agents.agent import create_runtime
from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestiona el ciclo de vida de la aplicación.

    Startup:
        - Inicializa el AgentRuntime (grafo + checkpointer).
        - Lo almacena en app.state para inyección de dependencias.

    Shutdown:
        - Cierra el runtime y libera recursos (checkpointer SQLite).
    """
    logger.info(
        "Nexia API inicializando (env=%s, debug=%s)",
        settings.environment,
        settings.debug,
    )

    # Startup: crear el runtime del orquestador
    orchestrator_runtime = await create_runtime()
    app.state.orchestrator_runtime = orchestrator_runtime

    logger.info("Nexia API lista — runtime del agente inicializado")

    yield

    # Shutdown: cerrar el runtime
    await orchestrator_runtime.close()
    logger.info("Nexia API cerrada — recursos liberados")
