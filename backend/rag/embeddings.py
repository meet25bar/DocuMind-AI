"""Local embedding model wrapper using sentence-transformers/all-MiniLM-L6-v2."""

from __future__ import annotations

import logging
import threading
import numpy as np

from backend.config import EMBEDDING_MODEL

logger = logging.getLogger(__name__)


class LocalEmbeddingEngine:
    """Thread-safe singleton wrapper for local sentence-transformers embeddings."""

    def __init__(self, model_name: str = EMBEDDING_MODEL) -> None:
        self.model_name = model_name
        self._model = None
        self._lock = threading.Lock()
        self.dimension: int | None = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            logger.info("Loading local embedding model: %s", self.model_name)
            from sentence_transformers import SentenceTransformer

            try:
                self._model = SentenceTransformer(self.model_name, device="cpu", local_files_only=True)
            except Exception:
                self._model = SentenceTransformer(self.model_name, device="cpu")
            dim_fn = getattr(self._model, "get_embedding_dimension", None) or self._model.get_sentence_embedding_dimension
            self.dimension = int(dim_fn())
            logger.info(
                "Loaded local embedding model %s (dim=%d)",
                self.model_name,
                self.dimension,
            )

    def embed_texts(self, texts: list[str], batch_size: int = 32) -> np.ndarray:
        """Encode texts into L2-normalized float32 embeddings (cosine similarity = dot product)."""
        if not texts:
            return np.empty((0, self.dimension or 384), dtype=np.float32)
        self._ensure_loaded()
        vectors = self._model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return np.asarray(vectors, dtype=np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        """Encode a single query into a normalized 2D float32 array of shape (1, dim)."""
        return self.embed_texts([query], batch_size=1)

    @property
    def is_loaded(self) -> bool:
        return self._model is not None


_engine: LocalEmbeddingEngine | None = None


def get_embedding_engine() -> LocalEmbeddingEngine:
    global _engine
    if _engine is None:
        _engine = LocalEmbeddingEngine()
    return _engine
