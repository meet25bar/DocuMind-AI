"""DocuMind AI FastAPI entry point."""

from __future__ import annotations

import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api import chat, documents, evaluation, system
from backend.config import CORS_ORIGINS
from backend.ingestion.service import ensure_default_document_indexed

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting DocuMind AI backend (100%% local pipeline)...")
    try:
        doc = ensure_default_document_indexed()
        if doc:
            logger.info(
                "Default evaluation document ready: %s (%d pages, %d chunks)",
                doc["filename"],
                doc["page_count"],
                doc["chunk_count"],
            )
    except Exception as exc:
        logger.warning("Could not auto-index default document on startup: %s", exc)
    yield
    logger.info("Shutting down DocuMind AI backend.")


app = FastAPI(
    title="DocuMind AI — Private Document Intelligence Assistant",
    description="100% local, privacy-preserving RAG document QA assistant powered by <4B open-source LLM.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(evaluation.router)


@app.get("/")
def root() -> dict:
    return {
        "name": "DocuMind AI",
        "description": "Private Document Intelligence Assistant (100% Local RAG)",
        "docs": "/docs",
    }
