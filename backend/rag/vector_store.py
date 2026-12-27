"""Local persistent FAISS + BM25 vector store with document registry."""

from __future__ import annotations

import json
import logging
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from backend.config import VECTOR_STORE_DIR
from backend.ingestion.chunker import DocumentChunk

logger = logging.getLogger(__name__)


def tokenize_for_bm25(text: str) -> list[str]:
    """Simple alphanumeric tokenizer preserving course codes like PC208, BS104, EEC402."""
    return re.findall(r"[a-zA-Z0-9]+(?:-[a-zA-Z0-9]+)*", text.lower())


class LocalVectorStore:
    """Stores per-document chunks, normalized FAISS embeddings, and BM25 lexical index."""

    def __init__(self, store_dir: Path = VECTOR_STORE_DIR) -> None:
        self.store_dir = Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.registry_path = self.store_dir / "registry.json"
        self.chunks_path = self.store_dir / "chunks.json"
        self.embeddings_path = self.store_dir / "embeddings.npy"
        self.faiss_path = self.store_dir / "index.faiss"

        self._lock = threading.RLock()
        self.registry: dict[str, dict[str, Any]] = {}
        self.chunks: list[dict[str, Any]] = []
        self.embeddings: np.ndarray | None = None
        self.index: faiss.IndexFlatIP | None = None
        self.bm25: BM25Okapi | None = None
        self._bm25_corpus: list[list[str]] = []

        self.load()

    def load(self) -> None:
        """Load persisted registry, chunks, FAISS index, and rebuild BM25 in memory."""
        with self._lock:
            try:
                if self.registry_path.exists():
                    self.registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
                else:
                    self.registry = {}

                if self.chunks_path.exists():
                    self.chunks = json.loads(self.chunks_path.read_text(encoding="utf-8"))
                else:
                    self.chunks = []

                if self.embeddings_path.exists() and len(self.chunks) > 0:
                    self.embeddings = np.load(str(self.embeddings_path)).astype(np.float32)
                    dim = self.embeddings.shape[1]
                    if self.faiss_path.exists():
                        self.index = faiss.read_index(str(self.faiss_path))
                    else:
                        self.index = faiss.IndexFlatIP(dim)
                        self.index.add(self.embeddings)
                else:
                    self.embeddings = None
                    self.index = None

                self._rebuild_bm25()
                logger.info(
                    "Loaded LocalVectorStore: %d documents, %d chunks",
                    len(self.registry),
                    len(self.chunks),
                )
            except Exception as exc:
                logger.exception("Failed loading LocalVectorStore: %s", exc)
                raise

    def _rebuild_bm25(self) -> None:
        if not self.chunks:
            self.bm25 = None
            self._bm25_corpus = []
            return
        self._bm25_corpus = [tokenize_for_bm25(c["text"]) for c in self.chunks]
        self.bm25 = BM25Okapi(self._bm25_corpus)

    def _persist(self) -> None:
        self.registry_path.write_text(json.dumps(self.registry, indent=2), encoding="utf-8")
        self.chunks_path.write_text(json.dumps(self.chunks, ensure_ascii=False), encoding="utf-8")
        if self.embeddings is not None and len(self.chunks) > 0:
            np.save(str(self.embeddings_path), self.embeddings)
            if self.index is not None:
                faiss.write_index(self.index, str(self.faiss_path))
        else:
            for p in (self.embeddings_path, self.faiss_path):
                if p.exists():
                    p.unlink()

    def _rebuild_faiss_from_embeddings(self) -> None:
        if self.embeddings is None or len(self.chunks) == 0:
            self.index = None
            return
        dim = self.embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(self.embeddings)

    def upsert_document(
        self,
        doc_meta: dict[str, Any],
        chunks: list[DocumentChunk],
        embeddings: np.ndarray,
    ) -> dict[str, Any]:
        """Add or replace a document's chunks and embeddings atomically."""
        if len(chunks) != embeddings.shape[0]:
            raise ValueError("Chunk count does not match embedding matrix rows.")

        doc_id = doc_meta["doc_id"]
        with self._lock:
            # Remove previous vectors for this doc_id if re-indexing
            self._remove_chunks_unlocked(doc_id)

            new_chunk_dicts = [c.to_dict() for c in chunks]
            emb_f32 = np.asarray(embeddings, dtype=np.float32)

            if len(new_chunk_dicts) > 0:
                self.chunks.extend(new_chunk_dicts)
                if self.embeddings is None or self.embeddings.shape[0] == 0:
                    self.embeddings = emb_f32
                else:
                    self.embeddings = np.vstack([self.embeddings, emb_f32])

            self._rebuild_faiss_from_embeddings()
            self._rebuild_bm25()

            record = {
                **doc_meta,
                "chunk_count": len(new_chunk_dicts),
                "status": "indexed",
                "indexed_at": datetime.now(timezone.utc).isoformat(),
            }
            self.registry[doc_id] = record
            self._persist()
            logger.info("Indexed document %s with %d chunks", doc_id, len(new_chunk_dicts))
            return record

    def _remove_chunks_unlocked(self, doc_id: str) -> int:
        if not self.chunks:
            return 0
        keep_indices = [i for i, c in enumerate(self.chunks) if c["doc_id"] != doc_id]
        removed = len(self.chunks) - len(keep_indices)
        if removed == 0:
            return 0
        self.chunks = [self.chunks[i] for i in keep_indices]
        if self.embeddings is not None and keep_indices:
            self.embeddings = self.embeddings[keep_indices]
        else:
            self.embeddings = None
        return removed

    def delete_document(self, doc_id: str) -> bool:
        """Delete a document and its vectors from the local store."""
        with self._lock:
            existed = doc_id in self.registry
            self._remove_chunks_unlocked(doc_id)
            self.registry.pop(doc_id, None)
            self._rebuild_faiss_from_embeddings()
            self._rebuild_bm25()
            self._persist()
            return existed

    def list_documents(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self.registry.values())

    def get_document(self, doc_id: str) -> dict[str, Any] | None:
        with self._lock:
            return self.registry.get(doc_id)

    def get_chunk_indices_for_doc(self, doc_id: str | None) -> list[int]:
        with self._lock:
            if not doc_id:
                return list(range(len(self.chunks)))
            return [i for i, c in enumerate(self.chunks) if c["doc_id"] == doc_id]

    @property
    def is_ready(self) -> bool:
        with self._lock:
            return self.index is not None and len(self.chunks) > 0


_store: LocalVectorStore | None = None


def get_vector_store() -> LocalVectorStore:
    global _store
    if _store is None:
        _store = LocalVectorStore()
    return _store
