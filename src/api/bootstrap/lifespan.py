"""Application lifespan handler — startup and shutdown hooks."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.agents.agent import create_runtime
from src.core.adapters.qdrant import close_qdrant_store, initialize_qdrant_store
from src.core.config import settings
from src.core.logging import get_logger
from src.core.observability import configure_langsmith

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestiona el ciclo de vida de la aplicación.

    Startup:
        - Inicializa el Qdrant product knowledge store.
        - Inicializa el AgentRuntime (grafo + checkpointer).
        - Almacena el runtime en app.state para inyección de dependencias.

    Shutdown:
        - Cierra el runtime y libera recursos (checkpointer SQLite).
        - Cierra el Qdrant store.
    """
    logger.info(
        "Nexia API inicializando (env=%s, debug=%s)",
        settings.environment,
        settings.debug,
    )

    # Startup: configurar LangSmith tracing
    configure_langsmith()

    # Startup: inicializar Qdrant knowledge store
    initialize_qdrant_store(require_existing=False)

    # Startup: crear el runtime del orquestador
    orchestrator_runtime = await create_runtime()
    app.state.orchestrator_runtime = orchestrator_runtime

    logger.info("Nexia API lista — runtime y knowledge store inicializados")

    yield

    # Shutdown: cerrar recursos
    await orchestrator_runtime.close()
    close_qdrant_store()
    logger.info("Nexia API cerrada — recursos liberados")
