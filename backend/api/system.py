"""Dashboard, hardware, model health, and privacy status endpoints."""

from __future__ import annotations

import os
import platform
import subprocess

import psutil
from fastapi import APIRouter

from backend.config import DOCUMENTS_DIR, EMBEDDING_MODEL, VECTOR_STORE_DIR
from backend.models.schemas import HardwareStatus, PrivacyStatus, SystemStatusResponse
from backend.rag.llm_client import get_llm_client
from backend.rag.pipeline import get_rag_pipeline
from backend.rag.vector_store import get_vector_store

router = APIRouter(prefix="/api/system", tags=["System"])


def _probe_gpu() -> tuple[str | None, int | None, int | None]:
    try:
        out = subprocess.check_output(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.used",
                "--format=csv,noheader,nounits",
            ],
            timeout=3,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if not out:
            return None, None, None
        first = out.splitlines()[0].split(",")
        return first[0].strip(), int(first[1].strip()), int(first[2].strip())
    except Exception:
        return None, None, None


@router.get("/status", response_model=SystemStatusResponse)
def get_system_status() -> SystemStatusResponse:
    vm = psutil.virtual_memory()
    proc_ram_mb = round(psutil.Process().memory_info().rss / (1024 * 1024), 1)
    gpu_name, gpu_total, gpu_used = _probe_gpu()

    store = get_vector_store()
    docs = store.list_documents()
    default_doc = next((d for d in docs if d.get("is_default")), docs[0] if docs else None)

    llm = get_llm_client()
    model_status = llm.get_status()
    pipeline = get_rag_pipeline()

    return SystemStatusResponse(
        model=model_status,
        hardware=HardwareStatus(
            os=f"{platform.system()} {platform.release()}",
            cpu_count=os.cpu_count() or 1,
            ram_total_gb=round(vm.total / (1024**3), 2),
            ram_used_gb=round(vm.used / (1024**3), 2),
            ram_available_gb=round(vm.available / (1024**3), 2),
            process_ram_mb=proc_ram_mb,
            gpu_name=gpu_name,
            gpu_vram_total_mb=gpu_total,
            gpu_vram_used_mb=gpu_used,
        ),
        privacy=PrivacyStatus(
            embedding_model=EMBEDDING_MODEL,
            document_storage_path=str(DOCUMENTS_DIR),
            vector_storage_path=str(VECTOR_STORE_DIR),
        ),
        total_documents=len(docs),
        total_indexed_pages=sum(d.get("page_count", 0) for d in docs),
        total_chunks=len(store.chunks),
        questions_asked=pipeline.telemetry.questions_asked,
        average_latency_ms=pipeline.telemetry.average_latency_ms,
        vector_db_status="ready" if store.is_ready else "empty",
        default_doc_id=default_doc["doc_id"] if default_doc else None,
    )


@router.get("/health")
def health_check() -> dict:
    return {"status": "ok", "service": "DocuMind AI"}
