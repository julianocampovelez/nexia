"""Singleton AsyncSqliteSaver for agent state persistence.

Creates a single shared AsyncSqliteSaver instance for the entire process.
Initializes on demand the first time it is requested and reuses the same
SQLite file configured in settings.agents.checkpoints_db_path.

Exposes an explicit close to properly release the internal context manager
on application shutdown.
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)

# Persisted context manager to invoke __aexit__ on close.
_checkpointer_cm: AsyncSqliteSaver | None = None

# Singleton instance reused by async flows.
_checkpointer: AsyncSqliteSaver | None = None

# Lock to serialize concurrent initialization and shutdown.
_lock: asyncio.Lock | None = None


async def get_async_checkpointer() -> AsyncSqliteSaver:
    """Returns the shared async SQLite checkpointer for the process.

    If the instance does not exist, creates the SQLite file directory,
    builds the AsyncSqliteSaver and enters its context manager once.
    Subsequent calls reuse the same instance.
    """
    global _checkpointer_cm, _checkpointer, _lock

    if _checkpointer is not None:
        return _checkpointer

    if _lock is None:
        _lock = asyncio.Lock()

    async with _lock:
        if _checkpointer is None:
            db_path = await _resolve_db_path()
            logger.info("Initializing SQLite checkpointer: %s", db_path)
            _checkpointer_cm = AsyncSqliteSaver.from_conn_string(db_path)
            _checkpointer = await _checkpointer_cm.__aenter__()

    return _checkpointer


async def close_async_checkpointer() -> None:
    """Closes the shared checkpointer if it was initialized.

    Invokes __aexit__ on the context manager, releases the SQLite connection
    and clears global references.
    """
    global _checkpointer_cm, _checkpointer, _lock

    if _checkpointer_cm is None:
        return

    if _lock is None:
        _lock = asyncio.Lock()

    async with _lock:
        if _checkpointer_cm is None:
            return

        logger.info("Closing SQLite checkpointer")
        await _checkpointer_cm.__aexit__(None, None, None)
        _checkpointer_cm = None
        _checkpointer = None


async def _resolve_db_path() -> str:
    """Resolves and prepares the absolute path of the SQLite file.

    Reads settings.agents.checkpoints_db_path. If relative, resolves against
    the current working directory. Ensures the parent directory exists.
    """
    db_path = Path(settings.agents.checkpoints_db_path)

    if not db_path.is_absolute():
        db_path = Path.cwd() / db_path

    await asyncio.to_thread(db_path.parent.mkdir, parents=True, exist_ok=True)
    return db_path.resolve().as_posix()
