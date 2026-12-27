"""Central configuration for DocuMind AI backend."""

from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Storage directories (100% local)
DATA_DIR = BASE_DIR / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
VECTOR_STORE_DIR = DATA_DIR / "vector_store"
EVALUATION_DIR = DATA_DIR / "evaluation"
RESULTS_DIR = BASE_DIR / "results"
REPORTS_DIR = BASE_DIR / "reports"
RESEARCH_DIR = BASE_DIR / "research"

for _d in (DOCUMENTS_DIR, VECTOR_STORE_DIR, EVALUATION_DIR, RESULTS_DIR, REPORTS_DIR, RESEARCH_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# Default primary evaluation document
DEFAULT_DOC_FILENAME = "AICTE_UG_CSE_AIDS_Model_Curriculum.pdf"
DEFAULT_DOC_TITLE = "AICTE Model Curriculum for UG Degree Course in CSE (Artificial Intelligence & Data Science)"
MIN_PRIMARY_DOC_PAGES = int(os.getenv("MIN_PRIMARY_DOC_PAGES", "40"))

# Local LLM runtime (Ollama - zero cloud APIs, <4B parameter model)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:3b")
LLM_MODEL_PARAMS = os.getenv("LLM_MODEL_PARAMS", "3.09B")
LLM_MODEL_QUANT = os.getenv("LLM_MODEL_QUANT", "Q4_K_M")
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.1"))
LLM_NUM_CTX = int(os.getenv("LLM_NUM_CTX", "4096"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "512"))
LLM_TIMEOUT_SECONDS = int(os.getenv("LLM_TIMEOUT_SECONDS", "120"))

# Local embedding model
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# Chunking & retrieval defaults
DEFAULT_CHUNK_SIZE_TOKENS = int(os.getenv("CHUNK_SIZE_TOKENS", "500"))
DEFAULT_CHUNK_OVERLAP_TOKENS = int(os.getenv("CHUNK_OVERLAP_TOKENS", "100"))
DEFAULT_TOP_K = int(os.getenv("TOP_K", "5"))
DEFAULT_RETRIEVAL_MODE = os.getenv("RETRIEVAL_MODE", "hybrid")  # "dense" or "hybrid"
DEFAULT_RRF_K = int(os.getenv("RRF_K", "60"))

# Grounding / hallucination-prevention gate
# Cosine similarity threshold on normalized all-MiniLM-L6-v2 embeddings
SIMILARITY_REFUSAL_THRESHOLD = float(os.getenv("SIMILARITY_REFUSAL_THRESHOLD", "0.28"))

# Server
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if o.strip()
]

# Upload limits
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "50"))
