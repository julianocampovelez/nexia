"""Qdrant-backed product knowledge store for semantic search."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from langchain_core.embeddings import Embeddings
from qdrant_client import QdrantClient, models

from src.core.adapters.qdrant.embeddings import build_embeddings
from src.core.adapters.qdrant.models import Product, ProductSearchResult
from src.core.config.qdrant import QdrantSettings


class ProductKnowledgeStore:
    """Persistent Qdrant-backed product store for semantic retrieval."""

    def __init__(
        self,
        settings: QdrantSettings,
        embeddings: Embeddings | None = None,
        client: QdrantClient | None = None,
    ) -> None:
        self._settings = settings
        self._embeddings = embeddings
        self._client = client
        self._initialized = False

    def connect_existing(self) -> None:
        """Connects to an existing Qdrant collection (fails if not found)."""
        self._ensure_client()
        self._get_embeddings()

        if not self._collection_exists():
            raise RuntimeError(
                f"Qdrant collection '{self._settings.collection_name}' not found. "
                "Run seed script before starting the API."
            )

        self._initialized = True

    def initialize(self, force_reseed: bool = False) -> int:
        """Creates collection and seeds product data. Returns number of points inserted."""
        self._ensure_client()
        self._get_embeddings()

        should_seed = force_reseed or not self._collection_exists()
        if not should_seed:
            self._initialized = True
            return 0

        products_data = self._load_products()
        self._recreate_collection()

        texts = [item["text_to_vectorize"] for item in products_data]
        vectors = self._get_embeddings().embed_documents(texts)

        points = [
            models.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_URL, item["payload"]["id"])),
                vector=vector,
                payload=item["payload"],
            )
            for item, vector in zip(products_data, vectors, strict=True)
        ]

        self._client.upsert(collection_name=self._settings.collection_name, points=points)
        self._initialized = True
        return len(points)

    def clear(self) -> bool:
        """Deletes the collection entirely."""
        self._ensure_client()
        if not self._collection_exists():
            return False

        self._client.delete_collection(self._settings.collection_name)
        self._initialized = False
        return True

    def close(self) -> None:
        """Closes the Qdrant client and releases resources."""
        if self._client is not None:
            self._client.close()
        self._client = None
        self._embeddings = None
        self._initialized = False

    def search(
        self,
        query: str,
        limit: int | None = None,
        filters: dict | None = None,
    ) -> list[ProductSearchResult]:
        """Performs semantic search over the product collection.

        Args:
            query: Text query for embedding-based similarity search.
            limit: Max number of results.
            filters: Optional Qdrant payload filters. Supported keys:
                - categoria (str): exact match on product category
                - marca (str): exact match on brand
                - precio_min (int): minimum price (gte)
                - precio_max (int): maximum price (lte)
        """
        if not self._initialized or self._client is None:
            raise RuntimeError("Qdrant product store is not initialized.")

        if not query.strip():
            return []

        # Build Qdrant filter from provided conditions
        query_filter = self._build_filter(filters) if filters else None

        response = self._client.query_points(
            collection_name=self._settings.collection_name,
            query=self._get_embeddings().embed_query(query),
            query_filter=query_filter,
            limit=limit or self._settings.top_k,
            with_payload=True,
        )

        results: list[ProductSearchResult] = []
        for point in response.points:
            payload = point.payload or {}
            product = Product.model_validate(payload)
            results.append(
                ProductSearchResult(product=product, score=float(point.score))
            )

        return results

    @staticmethod
    def _build_filter(filters: dict) -> models.Filter | None:
        """Builds a Qdrant Filter from a dict of conditions."""
        conditions: list = []

        if category := filters.get("category"):
            conditions.append(
                models.FieldCondition(
                    key="category",
                    match=models.MatchValue(value=category.lower()),
                )
            )

        if brand := filters.get("brand"):
            conditions.append(
                models.FieldCondition(
                    key="brand",
                    match=models.MatchValue(value=brand),
                )
            )

        if (price_min := filters.get("price_min")) is not None and price_min > 0:
            conditions.append(
                models.FieldCondition(
                    key="price",
                    range=models.Range(gte=price_min),
                )
            )

        if (price_max := filters.get("price_max")) is not None and price_max > 0:
            conditions.append(
                models.FieldCondition(
                    key="price",
                    range=models.Range(lte=price_max),
                )
            )

        if not conditions:
            return None

        return models.Filter(must=conditions)

    # ─── Private ───

    def _recreate_collection(self) -> None:
        if self._collection_exists():
            self._client.delete_collection(self._settings.collection_name)

        self._client.create_collection(
            collection_name=self._settings.collection_name,
            vectors_config=models.VectorParams(
                size=self._get_embeddings().vector_size,
                distance=models.Distance.COSINE,
            ),
        )

    def _collection_exists(self) -> bool:
        return self._client.collection_exists(self._settings.collection_name)

    def _ensure_client(self) -> None:
        if self._client is None:
            self._client = QdrantClient(url=self._settings.url)

    def _get_embeddings(self) -> Embeddings:
        if self._embeddings is None:
            self._embeddings = build_embeddings(self._settings.embeddings)
        return self._embeddings

    def _load_products(self) -> list[dict]:
        knowledge_file = Path(self._settings.knowledge_file)
        if not knowledge_file.is_absolute():
            knowledge_file = Path.cwd() / knowledge_file

        return json.loads(knowledge_file.read_text(encoding="utf-8"))
