"""Grounded QA and SSE streaming chat endpoints."""

from __future__ import annotations

import json
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from backend.models.schemas import ChatRequest, ChatResponse
from backend.rag.pipeline import get_rag_pipeline
from backend.rag.vector_store import get_vector_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("", response_model=ChatResponse)
def chat_query(payload: ChatRequest) -> ChatResponse:
    store = get_vector_store()
    if not store.is_ready:
        raise HTTPException(
            status_code=503,
            detail="Vector database is empty. Please upload and index a PDF document first.",
        )
    if payload.doc_id and not store.get_document(payload.doc_id):
        raise HTTPException(status_code=404, detail=f"Document '{payload.doc_id}' not found.")

    pipeline = get_rag_pipeline()
    try:
        return pipeline.ask(
            question=payload.question.strip(),
            doc_id=payload.doc_id,
            top_k=payload.top_k,
            retrieval_mode=payload.retrieval_mode,
            similarity_threshold=payload.similarity_threshold,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Chat query failed")
        raise HTTPException(status_code=500, detail=f"Internal error: {exc}") from exc


@router.post("/stream")
def chat_stream(payload: ChatRequest) -> StreamingResponse:
    store = get_vector_store()
    if not store.is_ready:
        raise HTTPException(
            status_code=503,
            detail="Vector database is empty. Please upload and index a PDF document first.",
        )
    if payload.doc_id and not store.get_document(payload.doc_id):
        raise HTTPException(status_code=404, detail=f"Document '{payload.doc_id}' not found.")

    pipeline = get_rag_pipeline()

    def event_generator():
        try:
            for item in pipeline.stream_ask(
                question=payload.question.strip(),
                doc_id=payload.doc_id,
                top_k=payload.top_k,
                retrieval_mode=payload.retrieval_mode,
                similarity_threshold=payload.similarity_threshold,
            ):
                yield f"event: {item['event']}\ndata: {json.dumps(item['data'])}\n\n"
        except Exception as exc:
            logger.exception("Streaming error")
            yield f"event: error\ndata: {json.dumps({'detail': str(exc)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
