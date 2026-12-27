"""Document upload, listing, deletion, re-indexing, and PDF serving endpoints."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.config import (
    DEFAULT_CHUNK_OVERLAP_TOKENS,
    DEFAULT_CHUNK_SIZE_TOKENS,
    DOCUMENTS_DIR,
    MAX_UPLOAD_SIZE_MB,
    MIN_PRIMARY_DOC_PAGES,
)
from backend.ingestion.pdf_parser import parse_pdf, validate_pdf_bytes
from backend.ingestion.service import index_pdf_file, make_doc_id
from backend.models.schemas import DocumentInfo, ReindexRequest
from backend.rag.vector_store import get_vector_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["Documents"])


def _safe_filename(name: str) -> str:
    base = Path(name).name
    cleaned = "".join(c if (c.isalnum() or c in "._- ") else "_" for c in base).strip()
    if not cleaned.lower().endswith(".pdf"):
        cleaned += ".pdf"
    return cleaned


@router.get("", response_model=list[DocumentInfo])
def list_documents() -> list[DocumentInfo]:
    store = get_vector_store()
    docs = store.list_documents()
    docs.sort(key=lambda d: (not d.get("is_default", False), d.get("filename", "")))
    return [DocumentInfo(**d) for d in docs]


@router.post("/upload", response_model=DocumentInfo)
async def upload_document(
    file: UploadFile = File(...),
    chunk_size_tokens: int = Form(default=DEFAULT_CHUNK_SIZE_TOKENS),
    chunk_overlap_tokens: int = Form(default=DEFAULT_CHUNK_OVERLAP_TOKENS),
    require_min_pages: bool = Form(default=False),
) -> DocumentInfo:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    if chunk_size_tokens < 100 or chunk_size_tokens > 1500:
        raise HTTPException(status_code=400, detail="chunk_size_tokens must be between 100 and 1500.")
    if chunk_overlap_tokens < 0 or chunk_overlap_tokens >= chunk_size_tokens:
        raise HTTPException(
            status_code=400,
            detail="chunk_overlap_tokens must be >= 0 and less than chunk_size_tokens.",
        )

    data = await file.read()
    try:
        validate_pdf_bytes(data, max_size_mb=MAX_UPLOAD_SIZE_MB)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    safe_name = _safe_filename(file.filename)
    dest_path = DOCUMENTS_DIR / safe_name
    dest_path.write_bytes(data)

    try:
        parsed = parse_pdf(dest_path)
        if require_min_pages and parsed.page_count < MIN_PRIMARY_DOC_PAGES:
            dest_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Document has {parsed.page_count} pages, below the "
                    f"{MIN_PRIMARY_DOC_PAGES}-page minimum required for primary evaluation."
                ),
            )
        record = index_pdf_file(
            pdf_path=dest_path,
            doc_id=make_doc_id(safe_name),
            chunk_size_tokens=chunk_size_tokens,
            chunk_overlap_tokens=chunk_overlap_tokens,
            is_default=False,
            source_note="User uploaded locally",
        )
        return DocumentInfo(**record)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Failed to index uploaded PDF %s", safe_name)
        raise HTTPException(status_code=500, detail=f"Failed to index document: {exc}") from exc


@router.post("/{doc_id}/reindex", response_model=DocumentInfo)
def reindex_document(doc_id: str, payload: ReindexRequest) -> DocumentInfo:
    store = get_vector_store()
    existing = store.get_document(doc_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Document not found.")
    pdf_path = DOCUMENTS_DIR / existing["filename"]
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="Underlying PDF file missing from local storage.")
    try:
        record = index_pdf_file(
            pdf_path=pdf_path,
            doc_id=doc_id,
            title=existing.get("title"),
            chunk_size_tokens=payload.chunk_size_tokens,
            chunk_overlap_tokens=payload.chunk_overlap_tokens,
            is_default=existing.get("is_default", False),
            source_note=existing.get("source_note"),
        )
        return DocumentInfo(**record)
    except Exception as exc:
        logger.exception("Re-index failed for %s", doc_id)
        raise HTTPException(status_code=500, detail=f"Re-index failed: {exc}") from exc


@router.delete("/{doc_id}")
def delete_document(doc_id: str) -> dict:
    store = get_vector_store()
    existing = store.get_document(doc_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Document not found.")
    store.delete_document(doc_id)
    if not existing.get("is_default", False):
        pdf_path = DOCUMENTS_DIR / existing["filename"]
        pdf_path.unlink(missing_ok=True)
    return {"deleted": True, "doc_id": doc_id, "filename": existing["filename"]}


@router.get("/{doc_id}/file")
def get_document_file(doc_id: str) -> FileResponse:
    """Serve the local PDF so the Citation & Evidence Viewer can jump to the exact page."""
    store = get_vector_store()
    existing = store.get_document(doc_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Document not found.")
    pdf_path = DOCUMENTS_DIR / existing["filename"]
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF file not found on disk.")
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=existing["filename"],
        headers={"Content-Disposition": f'inline; filename="{existing["filename"]}"'},
    )


@router.get("/{doc_id}/pages/{page_number}")
def get_document_page_text(doc_id: str, page_number: int) -> dict:
    """Return extracted text and metadata for a specific PDF page."""
    store = get_vector_store()
    existing = store.get_document(doc_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Document not found.")
    pdf_path = DOCUMENTS_DIR / existing["filename"]
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF file not found on disk.")
    parsed = parse_pdf(pdf_path)
    if page_number < 1 or page_number > parsed.page_count:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid page number {page_number}. Document has {parsed.page_count} pages.",
        )
    page = parsed.pages[page_number - 1]
    return {
        "doc_id": doc_id,
        "filename": existing["filename"],
        "page_number": page.page_number,
        "total_pages": parsed.page_count,
        "text": page.text,
    }
