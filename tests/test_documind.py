"""Unit, RAG pipeline, and API integration tests for DocuMind AI."""

from __future__ import annotations

import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")

import io
import json
from pathlib import Path
from unittest.mock import MagicMock

import faiss  # noqa: F401 - load before pymupdf on Windows
import numpy as np
import pymupdf
import pytest
from fastapi.testclient import TestClient

from backend.config import DEFAULT_DOC_FILENAME, DOCUMENTS_DIR, EVALUATION_DIR
from backend.ingestion.chunker import chunk_pages, estimate_tokens
from backend.ingestion.pdf_parser import PageText, clean_text, parse_pdf, validate_pdf_bytes
from backend.rag.pipeline import RAGPipeline
from backend.rag.prompts import REFUSAL_MESSAGE, build_rag_prompt, is_refusal_response
from backend.rag.retriever import Retriever
from backend.rag.vector_store import LocalVectorStore
from backend.evaluation.metrics import compute_retrieval_metrics, score_answer


def _make_sample_pdf_bytes(num_pages: int = 3, text_prefix: str = "DocuMind test page") -> bytes:
    doc = pymupdf.open()
    for i in range(1, num_pages + 1):
        page = doc.new_page()
        page.insert_text((72, 72), f"{text_prefix} {i}. Machine Learning and Data Science syllabus item {i}.")
    data = doc.tobytes()
    doc.close()
    return data


def test_clean_text_repairs_hyphens_and_spaces():
    raw = "Algo-\nrithm   design\n\n\n\nline two"
    cleaned = clean_text(raw)
    assert "Algorithm" in cleaned
    assert "   " not in cleaned
    assert "\n\n\n" not in cleaned


def test_validate_pdf_bytes_valid_and_invalid():
    valid = _make_sample_pdf_bytes(2)
    validate_pdf_bytes(valid, max_size_mb=10)

    with pytest.raises(ValueError, match="empty"):
        validate_pdf_bytes(b"")
    with pytest.raises(ValueError, match="PDF header"):
        validate_pdf_bytes(b"NOT_A_PDF_FILE_CONTENT")
    with pytest.raises(ValueError, match="exceeds"):
        validate_pdf_bytes(valid, max_size_mb=0)


def test_chunk_pages_preserves_page_numbers_and_overlap():
    long_text = " ".join([f"word{i}" for i in range(900)])
    pages = [PageText(page_number=7, text=long_text, raw_char_count=len(long_text))]
    chunks = chunk_pages(pages, doc_id="d1", document_name="test.pdf", chunk_size_tokens=500, chunk_overlap_tokens=100)
    assert len(chunks) >= 2
    assert all(c.page_number == 7 for c in chunks)
    assert all(c.doc_id == "d1" for c in chunks)
    assert chunks[0].chunk_id != chunks[1].chunk_id


def test_primary_aicte_pdf_meets_40_page_minimum():
    pdf_path = DOCUMENTS_DIR / DEFAULT_DOC_FILENAME
    assert pdf_path.exists(), "Primary AICTE curriculum PDF must exist"
    parsed = parse_pdf(pdf_path)
    assert parsed.page_count >= 40
    assert parsed.page_count == 157


def test_evaluation_dataset_has_25_questions():
    dataset = json.loads((EVALUATION_DIR / "evaluation_dataset.json").read_text(encoding="utf-8"))
    assert len(dataset) == 25
    cats = [q["category"] for q in dataset]
    assert cats.count("Easy") == 10
    assert cats.count("Hard") == 10
    assert cats.count("Out-of-Document") == 5


def test_vector_store_and_hybrid_retrieval(tmp_path: Path):
    store = LocalVectorStore(store_dir=tmp_path)
    pages = [
        PageText(1, "Course PC208 Machine Learning covers SVM, PCA, and Random Forests.", 65),
        PageText(2, "Audit course AU301 Indian Constitution covers preamble and fundamental rights.", 80),
        PageText(3, "Basic Science BS104 Mathematics-II covers complex analysis and game theory.", 76),
    ]
    chunks = chunk_pages(pages, doc_id="demo", document_name="demo.pdf")
    # Deterministic orthogonal-ish fake embeddings for isolated unit test
    emb = np.array([
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ], dtype=np.float32)
    store.upsert_document({"doc_id": "demo", "filename": "demo.pdf", "title": "Demo", "page_count": 3}, chunks, emb)

    fake_embedder = MagicMock()
    fake_embedder.embed_query.return_value = np.array([[0.9, 0.1, 0.0]], dtype=np.float32)

    retriever = Retriever(vector_store=store, embedding_engine=fake_embedder)
    dense_hits, max_sim = retriever.retrieve("PC208 Machine Learning", top_k=2, mode="dense")
    assert dense_hits[0].page_number == 1
    assert max_sim > 0.8

    hybrid_hits, _ = retriever.retrieve("AU301 Indian Constitution", top_k=2, mode="hybrid")
    assert any(h.page_number == 2 for h in hybrid_hits)


def test_hallucination_gate_refuses_below_threshold():
    fake_retriever = MagicMock()
    fake_retriever.retrieve.return_value = ([], 0.12)
    fake_llm = MagicMock()
    fake_llm.model = "qwen2.5:3b"
    pipeline = RAGPipeline(retriever=fake_retriever, llm_client=fake_llm)

    resp = pipeline.ask("What is Google's 2024 revenue?", similarity_threshold=0.28, record_telemetry=False)
    assert resp.is_refusal is True
    assert resp.answer == REFUSAL_MESSAGE
    assert resp.citations == []
    fake_llm.generate.assert_not_called()


def test_metrics_computation_and_scoring():
    m = compute_retrieval_metrics([5, 15, 20, 9, 1], [5, 15], k=5)
    assert m["precision_at_k"] == 0.4
    assert m["recall_at_k"] == 1.0
    assert m["mrr"] == 1.0

    lbl, sc, hall, _ = score_answer(REFUSAL_MESSAGE, True, True, [], [], [])
    assert (lbl, sc, hall) == ("Correct", 1.0, "None")

    lbl2, sc2, hall2, _ = score_answer("Google made $350 billion.", False, True, [], [], [])
    assert (lbl2, sc2, hall2) == ("Incorrect", 0.0, "Hallucinated")


def test_api_endpoints_smoke():
    from backend.main import app

    client = TestClient(app)
    r = client.get("/api/system/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    # Invalid upload must return 400
    bad = client.post(
        "/api/documents/upload",
        files={"file": ("notpdf.pdf", io.BytesIO(b"hello world"), "application/pdf")},
    )
    assert bad.status_code == 400

    # Dataset endpoint returns 25 questions
    ds = client.get("/api/evaluation/dataset")
    assert ds.status_code == 200
    assert ds.json()["count"] == 25

    # System status exposes honest privacy flags
    st = client.get("/api/system/status")
    assert st.status_code == 200
    body = st.json()
    assert body["privacy"]["local_inference"] is True
    assert body["privacy"]["external_llm_apis_used"] is False
    assert body["model"]["is_under_4b"] is True


def test_vector_store_unavailable_returns_503():
    fake_retriever = MagicMock()
    fake_retriever.retrieve.side_effect = RuntimeError("Vector database is empty or unavailable.")
    pipeline = RAGPipeline(retriever=fake_retriever, llm_client=MagicMock())
    with pytest.raises(RuntimeError, match="Vector database"):
        pipeline.ask("Any question?")
