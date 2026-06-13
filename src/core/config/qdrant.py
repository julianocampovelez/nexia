"""Configuración específica del módulo Qdrant.

Variables de entorno con prefijo QDRANT_.
"""

from pathlib import Path

from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class QdrantEmbeddingsSettings(BaseModel):
    """Configuración del modelo de embeddings."""

    model_name: str = "all-MiniLM-L6-v2"
    vector_size: int = 384
    device: str = "cpu"
    trust_remote_code: bool = False
    batch_size: int = 64
    normalize: bool = True


class QdrantSettings(BaseSettings):
    """Configuración de conexión y colección Qdrant."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        env_prefix="QDRANT_",
        extra="ignore",
    )

    url: str = "http://localhost:6333"
    collection_name: str = "nexia_products"
    knowledge_file: str = "knowledge/products.json"
    top_k: int = 5
    embeddings: QdrantEmbeddingsSettings = QdrantEmbeddingsSettings()
