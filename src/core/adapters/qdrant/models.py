"""Models for the Qdrant product knowledge store."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Product(BaseModel):
    """Product record stored in Qdrant as payload."""

    model_config = ConfigDict(frozen=True)

    id: str
    nombre: str
    categoria: str
    marca: str
    precio: int
    precio_display: str
    stock: int
    keywords: list[str] = Field(default_factory=list)
    segmento: str = ""
    specs: dict = Field(default_factory=dict)
    garantia_meses: int = 12
    score_popularidad: float = 0.0


class ProductSearchResult(BaseModel):
    """Result from a vector similarity search."""

    model_config = ConfigDict(frozen=True)

    product: Product
    score: float
