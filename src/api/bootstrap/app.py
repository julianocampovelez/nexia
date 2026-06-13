"""Creación y configuración de la aplicación FastAPI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.bootstrap.lifespan import lifespan  # noqa: E402
from src.api.bootstrap.router import api_router
from src.core.config import settings
from src.core.logging import setup_logging

# Inicializar logging al importar el módulo
setup_logging()


def create_app() -> FastAPI:
    """Crea y configura la instancia de FastAPI."""
    app = FastAPI(
        title="Nexia API",
        description="API del asistente inteligente de compras Nexia",
        version=settings.api.version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix="/api/v1")

    return app
