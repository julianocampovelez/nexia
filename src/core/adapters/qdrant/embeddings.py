"""Embeddings builder for Qdrant vector store."""

from __future__ import annotations

import logging
from contextlib import contextmanager

from langchain_core.embeddings import Embeddings

from src.core.config.qdrant import QdrantEmbeddingsSettings


class SentenceTransformerEmbeddings(Embeddings):
    """Minimal sentence-transformer wrapper for Qdrant retrieval."""

    def __init__(self, settings: QdrantEmbeddingsSettings) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers is required. Install with: uv add sentence-transformers"
            ) from exc

        with _quiet_download_logs():
            self._model = SentenceTransformer(
                settings.model_name,
                device=settings.device,
                trust_remote_code=settings.trust_remote_code,
            )
        self._batch_size = settings.batch_size
        self._normalize = settings.normalize
        self.vector_size = settings.vector_size

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._encode(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._encode([text])[0]

    def _encode(self, texts: list[str]) -> list[list[float]]:
        encoded = self._model.encode(
            texts,
            batch_size=self._batch_size,
            normalize_embeddings=self._normalize,
            convert_to_numpy=True,
            show_progress_bar=False,
            truncate_dim=self.vector_size,
        )
        return encoded.tolist()


def build_embeddings(settings: QdrantEmbeddingsSettings) -> Embeddings:
    """Factory that builds the configured embeddings instance."""
    return SentenceTransformerEmbeddings(settings)


@contextmanager
def _quiet_download_logs():
    """Temporarily suppresses noisy Hugging Face download logs."""
    logger_names = ["httpx", "httpcore", "huggingface_hub", "huggingface_hub.file_download"]
    previous_levels: dict[str, int] = {}

    for name in logger_names:
        target = logging.getLogger(name)
        previous_levels[name] = target.level
        target.setLevel(logging.WARNING)

    try:
        yield
    finally:
        for name, level in previous_levels.items():
            logging.getLogger(name).setLevel(level)
