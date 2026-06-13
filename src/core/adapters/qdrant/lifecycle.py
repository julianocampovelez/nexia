"""Lifecycle management for the Qdrant product knowledge store."""

from __future__ import annotations

from src.core.adapters.qdrant.embeddings import build_embeddings
from src.core.adapters.qdrant.store import ProductKnowledgeStore
from src.core.config import get_settings
from src.core.logging import get_logger

logger = get_logger(__name__)

_store: ProductKnowledgeStore | None = None


def initialize_qdrant_store(
    *,
    force_reseed: bool = False,
    require_existing: bool = True,
) -> ProductKnowledgeStore:
    """Initializes the singleton product knowledge store.

    Args:
        force_reseed: If True, recreates the collection and re-seeds data.
        require_existing: If True, fails if collection doesn't exist (production mode).
    """
    global _store

    if _store is not None:
        return _store

    store = _build_store()
    if require_existing:
        store.connect_existing()
    else:
        count = store.initialize(force_reseed=force_reseed)
        if count:
            logger.info("Qdrant seeded with %d products", count)

    _store = store
    settings = get_settings().qdrant
    logger.info(
        "Qdrant store ready — collection=%s url=%s",
        settings.collection_name,
        settings.url,
    )
    return store


def get_qdrant_store() -> ProductKnowledgeStore:
    """Returns the initialized store singleton. Raises if not initialized."""
    if _store is None:
        raise RuntimeError("Qdrant product store is not initialized.")
    return _store


def close_qdrant_store() -> None:
    """Closes the store and releases resources."""
    global _store
    if _store is None:
        return
    _store.close()
    _store = None


def seed_qdrant_knowledge(force_reseed: bool = False) -> int:
    """Seeds the Qdrant collection with product data. Returns point count."""
    store = _build_store()
    try:
        return store.initialize(force_reseed=force_reseed)
    finally:
        store.close()


def clear_qdrant_collection() -> bool:
    """Deletes the Qdrant collection entirely."""
    store = _build_store()
    try:
        return store.clear()
    finally:
        store.close()


def _build_store() -> ProductKnowledgeStore:
    settings = get_settings().qdrant
    embeddings = build_embeddings(settings.embeddings)
    return ProductKnowledgeStore(settings=settings, embeddings=embeddings)
