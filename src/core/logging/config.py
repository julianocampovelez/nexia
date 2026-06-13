"""Configuración centralizada de logging para Nexia."""

import logging
import sys

from src.core.config.settings import settings

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging() -> None:
    """Configura el logging global de la aplicación.

    - En modo debug: nivel DEBUG, formato detallado.
    - En producción: nivel INFO, formato detallado.
    """
    level = logging.DEBUG if settings.debug else logging.INFO

    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        datefmt=DATE_FORMAT,
        handlers=[logging.StreamHandler(sys.stdout)],
        force=True,
    )

    logging.getLogger("aiosqlite").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Retorna un logger configurado con el nombre del módulo.

    Args:
        name: Nombre del módulo (típicamente __name__).

    Returns:
        Logger configurado.
    """
    return logging.getLogger(name)
