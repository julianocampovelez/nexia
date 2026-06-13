"""Singleton AsyncSqliteSaver para persistencia de estado del agente.

Crea una única instancia compartida de AsyncSqliteSaver para todo el proceso.
Se inicializa bajo demanda la primera vez que se solicita y reutiliza el mismo
archivo SQLite configurado en settings.agents.checkpoints_db_path.

Expone un cierre explícito para liberar el context manager interno al apagar
la aplicación.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)

# Context manager persistido para ejecutar __aexit__ al cerrar.
_checkpointer_cm: AsyncSqliteSaver | None = None

# Instancia singleton reutilizada por los flujos async.
_checkpointer: AsyncSqliteSaver | None = None

# Lock para serializar inicialización y cierre concurrente.
_lock: asyncio.Lock | None = None


async def get_async_checkpointer() -> AsyncSqliteSaver:
    """Retorna el checkpointer SQLite async compartido del proceso.

    Si la instancia no existe, crea el directorio del archivo SQLite,
    construye el AsyncSqliteSaver y entra su context manager una sola vez.
    Llamadas posteriores reutilizan la misma instancia.
    """
    global _checkpointer_cm, _checkpointer, _lock

    if _checkpointer is not None:
        return _checkpointer

    if _lock is None:
        _lock = asyncio.Lock()

    async with _lock:
        if _checkpointer is None:
            db_path = await _resolve_db_path()
            logger.info("Inicializando checkpointer SQLite: %s", db_path)
            _checkpointer_cm = AsyncSqliteSaver.from_conn_string(db_path)
            _checkpointer = await _checkpointer_cm.__aenter__()

    return _checkpointer


async def close_async_checkpointer() -> None:
    """Cierra el checkpointer compartido si fue inicializado.

    Invoca __aexit__ sobre el context manager, libera la conexión SQLite
    y limpia las referencias globales.
    """
    global _checkpointer_cm, _checkpointer, _lock

    if _checkpointer_cm is None:
        return

    if _lock is None:
        _lock = asyncio.Lock()

    async with _lock:
        if _checkpointer_cm is None:
            return

        logger.info("Cerrando checkpointer SQLite")
        await _checkpointer_cm.__aexit__(None, None, None)
        _checkpointer_cm = None
        _checkpointer = None


async def _resolve_db_path() -> str:
    """Resuelve y prepara la ruta absoluta del archivo SQLite.

    Lee settings.agents.checkpoints_db_path. Si es relativa, se resuelve
    contra el directorio de trabajo actual. Asegura que el directorio padre
    exista.
    """
    db_path = Path(settings.agents.checkpoints_db_path)

    if not db_path.is_absolute():
        db_path = Path.cwd() / db_path

    await asyncio.to_thread(db_path.parent.mkdir, parents=True, exist_ok=True)
    return db_path.resolve().as_posix()
