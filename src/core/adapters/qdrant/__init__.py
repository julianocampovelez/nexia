"""Qdrant adapter — vector search for product knowledge."""

from src.core.adapters.qdrant.lifecycle import (
    close_qdrant_store,
    get_qdrant_store,
    initialize_qdrant_store,
    seed_qdrant_knowledge,
    clear_qdrant_collection,
)
from src.core.adapters.qdrant.models import Product, ProductSearchResult

__all__ = [
    "Product",
    "ProductSearchResult",
    "clear_qdrant_collection",
    "close_qdrant_store",
    "get_qdrant_store",
    "initialize_qdrant_store",
    "seed_qdrant_knowledge",
]
