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
    """Manages the application lifecycle.

    Startup:
        - Configures LangSmith tracing.
        - Initializes the Qdrant product knowledge store.
        - Initializes the AgentRuntime (graph + checkpointer).
        - Stores the runtime in app.state for dependency injection.

    Shutdown:
        - Closes the runtime and releases resources (SQLite checkpointer).
        - Closes the Qdrant store.
    """
    logger.info(
        "Nexia API starting (env=%s, debug=%s)",
        settings.environment,
        settings.debug,
    )

    # Startup: configure LangSmith tracing
    configure_langsmith()

    # Startup: initialize Qdrant knowledge store
    initialize_qdrant_store(require_existing=False)

    # Startup: create orchestrator runtime
    orchestrator_runtime = await create_runtime()
    app.state.orchestrator_runtime = orchestrator_runtime

    logger.info("Nexia API ready — runtime and knowledge store initialized")

    yield

    # Shutdown: release resources
    await orchestrator_runtime.close()
    close_qdrant_store()
    logger.info("Nexia API stopped — resources released")
