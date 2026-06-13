"""Models for the Qdrant product knowledge store."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Product(BaseModel):
    """Product record stored in Qdrant as payload."""

    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    category: str
    brand: str
    price: int
    price_display: str
    stock: int
    keywords: list[str] = Field(default_factory=list)
    segment: str = ""
    specs: dict = Field(default_factory=dict)
    warranty_months: int = 12
    popularity_score: float = 0.0


class ProductSearchResult(BaseModel):
    """Result from a vector similarity search."""

    model_config = ConfigDict(frozen=True)

    product: Product
    score: float
