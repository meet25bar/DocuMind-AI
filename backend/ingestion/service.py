"""Ingestion and management helper for indexing PDFs into the local store."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

from backend.config import (
    DEFAULT_CHUNK_OVERLAP_TOKENS,
    DEFAULT_CHUNK_SIZE_TOKENS,
    DEFAULT_DOC_FILENAME,
    DEFAULT_DOC_TITLE,
    DOCUMENTS_DIR,
    MIN_PRIMARY_DOC_PAGES,
)
from backend.ingestion.chunker import chunk_pages
from backend.ingestion.pdf_parser import parse_pdf
from backend.rag.embeddings import get_embedding_engine
from backend.rag.vector_store import get_vector_store

logger = logging.getLogger(__name__)


def make_doc_id(filename: str) -> str:
    """Create a stable URL-safe document ID from filename."""
    stem = Path(filename).stem.lower()
    safe = "".join(c if c.isalnum() else "_" for c in stem).strip("_")[:48]
    short_hash = hashlib.sha1(filename.encode("utf-8")).hexdigest()[:6]
    return f"{safe}_{short_hash}" if safe else f"doc_{short_hash}"


def index_pdf_file(
    pdf_path: Path,
    doc_id: str | None = None,
    title: str | None = None,
    chunk_size_tokens: int = DEFAULT_CHUNK_SIZE_TOKENS,
    chunk_overlap_tokens: int = DEFAULT_CHUNK_OVERLAP_TOKENS,
    is_default: bool = False,
    source_note: str | None = None,
) -> dict[str, Any]:
    """Parse, chunk, embed locally, and persist a PDF document into FAISS + BM25."""
    parsed = parse_pdf(pdf_path)
    resolved_id = doc_id or make_doc_id(pdf_path.name)
    resolved_title = title or parsed.title

    chunks = chunk_pages(
        pages=parsed.pages,
        doc_id=resolved_id,
        document_name=pdf_path.name,
        chunk_size_tokens=chunk_size_tokens,
        chunk_overlap_tokens=chunk_overlap_tokens,
    )
    if not chunks:
        raise ValueError(f"No extractable text found in PDF '{pdf_path.name}'.")

    embedder = get_embedding_engine()
    embeddings = embedder.embed_texts([c.text for c in chunks])

    meta = {
        "doc_id": resolved_id,
        "filename": pdf_path.name,
        "title": resolved_title,
        "page_count": parsed.page_count,
        "file_size_mb": parsed.file_size_mb,
        "meets_40_page_requirement": parsed.page_count >= MIN_PRIMARY_DOC_PAGES,
        "chunk_size_tokens": chunk_size_tokens,
        "chunk_overlap_tokens": chunk_overlap_tokens,
        "is_default": is_default,
        "source_note": source_note,
    }
    store = get_vector_store()
    return store.upsert_document(meta, chunks, embeddings)


def ensure_default_document_indexed() -> dict[str, Any] | None:
    """Index the primary AICTE evaluation PDF automatically if present and not yet indexed."""
    default_path = DOCUMENTS_DIR / DEFAULT_DOC_FILENAME
    if not default_path.exists():
        logger.warning("Default document not found at %s", default_path)
        return None
    doc_id = make_doc_id(DEFAULT_DOC_FILENAME)
    store = get_vector_store()
    existing = store.get_document(doc_id)
    if existing and existing.get("status") == "indexed":
        return existing
    logger.info("Auto-indexing default evaluation document: %s", DEFAULT_DOC_FILENAME)
    return index_pdf_file(
        pdf_path=default_path,
        doc_id=doc_id,
        title=DEFAULT_DOC_TITLE,
        chunk_size_tokens=DEFAULT_CHUNK_SIZE_TOKENS,
        chunk_overlap_tokens=DEFAULT_CHUNK_OVERLAP_TOKENS,
        is_default=True,
        source_note="Official AICTE Portal (aicte.gov.in/sites/default/files/CS (AIDS).pdf)",
    )
