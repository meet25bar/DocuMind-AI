"""Retrieval strategies: Baseline Dense (FAISS) vs Improved Hybrid (Dense + BM25 + RRF)."""

from __future__ import annotations

import logging
from typing import Literal

import numpy as np

from backend.config import DEFAULT_RRF_K
from backend.models.schemas import Citation
from backend.rag.embeddings import LocalEmbeddingEngine, get_embedding_engine
from backend.rag.vector_store import LocalVectorStore, get_vector_store, tokenize_for_bm25

logger = logging.getLogger(__name__)


class Retriever:
    """Supports fair A/B comparison between Dense-only and Hybrid (Dense + BM25 + RRF)."""

    def __init__(
        self,
        vector_store: LocalVectorStore | None = None,
        embedding_engine: LocalEmbeddingEngine | None = None,
        rrf_k: int = DEFAULT_RRF_K,
    ) -> None:
        self.store = vector_store or get_vector_store()
        self.embedder = embedding_engine or get_embedding_engine()
        self.rrf_k = rrf_k

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        mode: Literal["dense", "hybrid"] = "hybrid",
        doc_id: str | None = None,
    ) -> tuple[list[Citation], float]:
        """Return ranked Citations and max dense cosine similarity across candidates.

        Note: `max_dense_score` is used by the hallucination-prevention gate so both
        dense and hybrid modes use the exact same semantic grounding threshold.
        """
        if not self.store.is_ready:
            raise RuntimeError("Vector database is empty or unavailable. Upload and index a PDF first.")

        allowed_indices = self.store.get_chunk_indices_for_doc(doc_id)
        if not allowed_indices:
            return [], 0.0
        allowed_set = set(allowed_indices)

        # 1. Dense semantic search via FAISS inner product (cosine similarity)
        q_vec = self.embedder.embed_query(query)
        n_total = len(self.store.chunks)
        dense_scores_all, dense_indices_all = self.store.index.search(q_vec, n_total)

        dense_ranked: list[tuple[int, float]] = []
        dense_score_map: dict[int, float] = {}
        for idx, score in zip(dense_indices_all[0], dense_scores_all[0]):
            if idx < 0 or idx not in allowed_set:
                continue
            f_score = float(score)
            dense_score_map[int(idx)] = f_score
            dense_ranked.append((int(idx), f_score))

        max_dense_score = dense_ranked[0][1] if dense_ranked else 0.0

        if mode == "dense":
            selected = dense_ranked[:top_k]
            citations = [
                Citation(
                    rank=rank,
                    chunk_id=self.store.chunks[idx]["chunk_id"],
                    doc_id=self.store.chunks[idx]["doc_id"],
                    document_name=self.store.chunks[idx]["document_name"],
                    page_number=self.store.chunks[idx]["page_number"],
                    passage=self.store.chunks[idx]["text"],
                    retrieval_score=round(score, 4),
                    dense_score=round(score, 4),
                    bm25_score=None,
                    retrieval_method="dense_faiss",
                )
                for rank, (idx, score) in enumerate(selected, start=1)
            ]
            return citations, max_dense_score

        # 2. Sparse lexical search via BM25Okapi
        query_tokens = tokenize_for_bm25(query)
        bm25_score_map: dict[int, float] = {}
        bm25_ranked: list[tuple[int, float]] = []
        if self.store.bm25 is not None and query_tokens:
            raw_bm25 = self.store.bm25.get_scores(query_tokens)
            for idx in allowed_indices:
                sc = float(raw_bm25[idx])
                bm25_score_map[idx] = sc
                if sc > 0.0:
                    bm25_ranked.append((idx, sc))
            bm25_ranked.sort(key=lambda x: x[1], reverse=True)

        # 3. Reciprocal Rank Fusion (RRF) combining dense + sparse candidate pools
        pool_depth = min(max(top_k * 6, 30), len(allowed_indices))
        rrf_scores: dict[int, float] = {}
        for rank, (idx, _) in enumerate(dense_ranked[:pool_depth], start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (self.rrf_k + rank)
        for rank, (idx, _) in enumerate(bm25_ranked[:pool_depth], start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (self.rrf_k + rank)

        fused = sorted(
            rrf_scores.items(),
            key=lambda x: (x[1], dense_score_map.get(x[0], 0.0)),
            reverse=True,
        )[:top_k]

        # Normalize RRF score to [0, 1] relative to theoretical max (rank 1 in both lists)
        max_possible_rrf = 2.0 / (self.rrf_k + 1.0)
        citations = [
            Citation(
                rank=rank,
                chunk_id=self.store.chunks[idx]["chunk_id"],
                doc_id=self.store.chunks[idx]["doc_id"],
                document_name=self.store.chunks[idx]["document_name"],
                page_number=self.store.chunks[idx]["page_number"],
                passage=self.store.chunks[idx]["text"],
                retrieval_score=round(min(1.0, rrf_score / max_possible_rrf), 4),
                dense_score=round(dense_score_map.get(idx, 0.0), 4),
                bm25_score=round(bm25_score_map.get(idx, 0.0), 4),
                retrieval_method="hybrid_rrf_dense_bm25",
            )
            for rank, (idx, rrf_score) in enumerate(fused, start=1)
        ]
        return citations, max_dense_score
