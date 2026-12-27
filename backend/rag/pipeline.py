"""End-to-end RAG pipeline with citation tracking, refusal gate, and telemetry."""

from __future__ import annotations

import logging
import threading
import time
from typing import Iterator, Literal

import psutil

from backend.config import DEFAULT_TOP_K, SIMILARITY_REFUSAL_THRESHOLD
from backend.models.schemas import ChatResponse, Citation
from backend.rag.llm_client import LocalLLMClient, get_llm_client
from backend.rag.prompts import (
    REFUSAL_MESSAGE,
    SYSTEM_PROMPT,
    build_rag_prompt,
    is_refusal_response,
)
from backend.rag.retriever import Retriever

logger = logging.getLogger(__name__)


class QueryTelemetry:
    """In-memory session telemetry for dashboard stats."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.questions_asked: int = 0
        self.total_latency_ms: float = 0.0

    def record(self, latency_ms: float) -> None:
        with self._lock:
            self.questions_asked += 1
            self.total_latency_ms += latency_ms

    @property
    def average_latency_ms(self) -> float:
        with self._lock:
            if self.questions_asked == 0:
                return 0.0
            return round(self.total_latency_ms / self.questions_asked, 1)


class RAGPipeline:
    """Coordinates retrieval, grounding threshold gate, local LLM generation, and citations."""

    def __init__(
        self,
        retriever: Retriever | None = None,
        llm_client: LocalLLMClient | None = None,
    ) -> None:
        self.retriever = retriever or Retriever()
        self.llm = llm_client or get_llm_client()
        self.telemetry = QueryTelemetry()

    def _get_process_ram_mb(self) -> float:
        proc = psutil.Process()
        return round(proc.memory_info().rss / (1024 * 1024), 1)

    def ask(
        self,
        question: str,
        doc_id: str | None = None,
        top_k: int = DEFAULT_TOP_K,
        retrieval_mode: Literal["dense", "hybrid"] = "hybrid",
        similarity_threshold: float | None = None,
        record_telemetry: bool = True,
    ) -> ChatResponse:
        """Execute full grounded RAG pipeline synchronously."""
        threshold = (
            SIMILARITY_REFUSAL_THRESHOLD if similarity_threshold is None else similarity_threshold
        )
        t_start = time.perf_counter()

        citations, max_dense_score = self.retriever.retrieve(
            query=question,
            top_k=top_k,
            mode=retrieval_mode,
            doc_id=doc_id,
        )
        t_after_retrieval = time.perf_counter()
        retrieval_ms = (t_after_retrieval - t_start) * 1000.0

        # Explicit retrieval-level hallucination prevention gate
        if not citations or max_dense_score < threshold:
            total_ms = (time.perf_counter() - t_start) * 1000.0
            if record_telemetry:
                self.telemetry.record(total_ms)
            return ChatResponse(
                answer=REFUSAL_MESSAGE,
                citations=[],
                is_refusal=True,
                refusal_reason=(
                    f"Top semantic retrieval score ({max_dense_score:.3f}) fell below "
                    f"grounding threshold ({threshold:.2f})."
                ),
                latency_ms=round(total_ms, 1),
                retrieval_ms=round(retrieval_ms, 1),
                generation_ms=0.0,
                model=self.llm.model,
                retrieval_mode=retrieval_mode,
                top_k=top_k,
                max_dense_score=round(max_dense_score, 4),
                process_ram_mb=self._get_process_ram_mb(),
            )

        user_prompt = build_rag_prompt(question, citations)
        t_gen_start = time.perf_counter()
        answer = self.llm.generate(SYSTEM_PROMPT, user_prompt)
        generation_ms = (time.perf_counter() - t_gen_start) * 1000.0
        total_ms = (time.perf_counter() - t_start) * 1000.0

        refused = is_refusal_response(answer)
        if refused:
            final_answer = REFUSAL_MESSAGE
            final_citations: list[Citation] = []
            refusal_reason = "Local LLM verified the retrieved passages do not contain the answer."
        else:
            final_answer = answer
            final_citations = citations
            refusal_reason = None

        if record_telemetry:
            self.telemetry.record(total_ms)

        return ChatResponse(
            answer=final_answer,
            citations=final_citations,
            is_refusal=refused,
            refusal_reason=refusal_reason,
            latency_ms=round(total_ms, 1),
            retrieval_ms=round(retrieval_ms, 1),
            generation_ms=round(generation_ms, 1),
            model=self.llm.model,
            retrieval_mode=retrieval_mode,
            top_k=top_k,
            max_dense_score=round(max_dense_score, 4),
            process_ram_mb=self._get_process_ram_mb(),
        )

    def stream_ask(
        self,
        question: str,
        doc_id: str | None = None,
        top_k: int = DEFAULT_TOP_K,
        retrieval_mode: Literal["dense", "hybrid"] = "hybrid",
        similarity_threshold: float | None = None,
    ) -> Iterator[dict]:
        """Yield structured events for Server-Sent Events (SSE) streaming."""
        threshold = (
            SIMILARITY_REFUSAL_THRESHOLD if similarity_threshold is None else similarity_threshold
        )
        t_start = time.perf_counter()

        citations, max_dense_score = self.retriever.retrieve(
            query=question,
            top_k=top_k,
            mode=retrieval_mode,
            doc_id=doc_id,
        )
        retrieval_ms = (time.perf_counter() - t_start) * 1000.0

        if not citations or max_dense_score < threshold:
            total_ms = (time.perf_counter() - t_start) * 1000.0
            self.telemetry.record(total_ms)
            yield {
                "event": "metadata",
                "data": {
                    "citations": [],
                    "is_refusal": True,
                    "refusal_reason": (
                        f"Top semantic retrieval score ({max_dense_score:.3f}) fell below "
                        f"grounding threshold ({threshold:.2f})."
                    ),
                    "retrieval_ms": round(retrieval_ms, 1),
                    "max_dense_score": round(max_dense_score, 4),
                    "retrieval_mode": retrieval_mode,
                    "model": self.llm.model,
                },
            }
            yield {"event": "token", "data": {"text": REFUSAL_MESSAGE}}
            yield {
                "event": "done",
                "data": {
                    "answer": REFUSAL_MESSAGE,
                    "is_refusal": True,
                    "citations": [],
                    "latency_ms": round(total_ms, 1),
                    "retrieval_ms": round(retrieval_ms, 1),
                    "generation_ms": 0.0,
                    "process_ram_mb": self._get_process_ram_mb(),
                },
            }
            return

        yield {
            "event": "metadata",
            "data": {
                "citations": [c.model_dump() for c in citations],
                "is_refusal": False,
                "retrieval_ms": round(retrieval_ms, 1),
                "max_dense_score": round(max_dense_score, 4),
                "retrieval_mode": retrieval_mode,
                "model": self.llm.model,
            },
        }

        user_prompt = build_rag_prompt(question, citations)
        t_gen_start = time.perf_counter()
        collected: list[str] = []
        for token in self.llm.stream_generate(SYSTEM_PROMPT, user_prompt):
            collected.append(token)
            yield {"event": "token", "data": {"text": token}}

        full_answer = "".join(collected).strip()
        generation_ms = (time.perf_counter() - t_gen_start) * 1000.0
        total_ms = (time.perf_counter() - t_start) * 1000.0
        refused = is_refusal_response(full_answer)
        self.telemetry.record(total_ms)

        yield {
            "event": "done",
            "data": {
                "answer": REFUSAL_MESSAGE if refused else full_answer,
                "is_refusal": refused,
                "refusal_reason": (
                    "Local LLM verified the retrieved passages do not contain the answer."
                    if refused
                    else None
                ),
                "citations": [] if refused else [c.model_dump() for c in citations],
                "latency_ms": round(total_ms, 1),
                "retrieval_ms": round(retrieval_ms, 1),
                "generation_ms": round(generation_ms, 1),
                "process_ram_mb": self._get_process_ram_mb(),
            },
        }


_pipeline: RAGPipeline | None = None


def get_rag_pipeline() -> RAGPipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = RAGPipeline()
    return _pipeline
