"""Módulo centralizado de logging para Nexia.

Uso:
    from src.core.logging import get_logger, setup_logging

    logger = get_logger(__name__)
    logger.info("Mensaje informativo")
"""

from src.core.logging.config import get_logger, setup_logging

__all__ = ["get_logger", "setup_logging"]
