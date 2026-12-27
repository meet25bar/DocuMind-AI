"""Pydantic schemas for DocuMind AI API."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class DocumentInfo(BaseModel):
    doc_id: str
    filename: str
    title: str
    page_count: int
    chunk_count: int
    file_size_mb: float
    status: Literal["indexed", "processing", "error", "pending"]
    meets_40_page_requirement: bool
    indexed_at: str | None = None
    chunk_size_tokens: int
    chunk_overlap_tokens: int
    is_default: bool = False
    source_note: str | None = None


class Citation(BaseModel):
    rank: int
    chunk_id: str
    doc_id: str
    document_name: str
    page_number: int
    passage: str
    retrieval_score: float = Field(
        description="Retrieval similarity/fusion score (not factual confidence)."
    )
    dense_score: float | None = None
    bm25_score: float | None = None
    retrieval_method: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    doc_id: str | None = None
    top_k: int = Field(default=5, ge=1, le=10)
    retrieval_mode: Literal["dense", "hybrid"] = "hybrid"
    similarity_threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    is_refusal: bool
    refusal_reason: str | None = None
    latency_ms: float
    retrieval_ms: float
    generation_ms: float
    model: str
    retrieval_mode: str
    top_k: int
    max_dense_score: float
    process_ram_mb: float


class ReindexRequest(BaseModel):
    chunk_size_tokens: int = Field(default=500, ge=100, le=1500)
    chunk_overlap_tokens: int = Field(default=100, ge=0, le=500)


class HardwareStatus(BaseModel):
    os: str
    cpu_count: int
    ram_total_gb: float
    ram_used_gb: float
    ram_available_gb: float
    process_ram_mb: float
    gpu_name: str | None = None
    gpu_vram_total_mb: int | None = None
    gpu_vram_used_mb: int | None = None


class ModelStatus(BaseModel):
    name: str
    parameters: str
    quantization: str
    runtime: str = "Ollama (Local)"
    status: Literal["ready", "loading", "unavailable"]
    memory_mb: float | None = None
    vram_mb: float | None = None
    is_under_4b: bool = True
    available_models: list[str] = []
    error: str | None = None


class PrivacyStatus(BaseModel):
    local_inference: bool = True
    local_embeddings: bool = True
    local_vector_db: bool = True
    external_llm_apis_used: bool = False
    cloud_inference: bool = False
    embedding_model: str
    vector_db_engine: str = "FAISS (IndexFlatIP) + BM25Okapi"
    document_storage_path: str
    vector_storage_path: str


class SystemStatusResponse(BaseModel):
    app_name: str = "DocuMind AI"
    tagline: str = "Private Document Intelligence Assistant"
    model: ModelStatus
    hardware: HardwareStatus
    privacy: PrivacyStatus
    total_documents: int
    total_indexed_pages: int
    total_chunks: int
    questions_asked: int
    average_latency_ms: float
    vector_db_status: Literal["ready", "empty", "error"]
    default_doc_id: str | None = None
