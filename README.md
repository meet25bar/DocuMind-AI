# DocuMind AI — Private Document Intelligence Assistant

> **100% local, privacy-first RAG document QA assistant** powered by an open-source language model with fewer than 4 billion parameters (`qwen2.5:3b`, ~3.09B params, Q4_K_M quantization), local embeddings (`all-MiniLM-L6-v2`), and hybrid retrieval (`FAISS + BM25Okapi + RRF`). Built for the **Reducate.ai / Planto.ai AI & Data Science Internship Assignment**.

**Core Principle:** Universities and enterprises should be able to use AI without sending confidential academic or institutional documents to external cloud AI services.

## Submission Deliverables (Quick Links)

| Deliverable | File / Link |
|---|---|
| **Part A — On-Device RAG App (<4B LLM)** | `backend/` + `frontend/` (see Quick Start below — runs in <10 min after model download) |
| **Part B — 25-Question Evaluation Sheet** | [`results/evaluation_results.xlsx`](./results/evaluation_results.xlsx) · [`baseline_results.csv`](./results/baseline_results.csv) · [`improved_results.csv`](./results/improved_results.csv) |
| **Part B — Reports & 3 Worst Failures** | [`reports/evaluation_report.pdf`](./reports/evaluation_report.pdf) · [`reports/experiment_comparison.pdf`](./reports/experiment_comparison.pdf) · [`reports/failure_analysis.pdf`](./reports/failure_analysis.pdf) |
| **Part C — 25 Indian Private Universities Sheet** | [`research/university_research.xlsx`](./research/university_research.xlsx) · [`research/university_research_report.md`](./research/university_research_report.md) |
| **Part D — 3-Minute Demo & Pitch** | **[Watch Demo Video](https://youtu.be/Rw6aVfYAhbA)** · **[Watch 2-Min Intro Video](https://youtu.be/aD99rinBZe0)** · Script: [`demo/pitch_script.md`](./demo/pitch_script.md) · Checklist: [`demo/demo_checklist.md`](./demo/demo_checklist.md) |
| **One-Page Submission Note** | [`docs/one_page_note.md`](./docs/one_page_note.md) (tools used, time spent, Week 1 plan) |
| **System Architecture** | [`docs/architecture.md`](./docs/architecture.md) |

### Key Measured Results (Honest, Reproduced Locally on RTX 4060 8 GB)

| Metric | Baseline (Dense FAISS) | Improved (Hybrid RRF) | Delta |
|---|---:|---:|---:|
| **Weighted Accuracy** | 70.0% | **72.0%** | **+2.0 pp** |
| **Strict Accuracy** | 64.0% (16/25) | **68.0% (17/25)** | **+4.0 pp** |
| **OOD Correct Refusals** | 5/5 (100%) | 5/5 (100%) | 0.0 pp |
| **Precision@5 / Recall@5 / MRR@5** | 0.280 / 0.584 / 0.654 | **0.370 / 0.677 / 0.829** | **+0.090 / +0.094 / +0.175** |
| **Avg / Median Latency** | 4.95 s / 3.80 s | 5.09 s / 3.89 s | +0.15 s |
| **Model VRAM / Peak GPU** | 2,059 MB / 2,187 MiB | 2,059 MB / 2,187 MiB | Identical |

---

## Features

- **100% On-Device Pipeline:** Zero paid LLM APIs, zero cloud inference, zero external vector databases. Even frontend fonts use an offline system stack.
- **<4B Open-Source Local LLM:** Runs `qwen2.5:3b` (3.09B parameters, Q4_K_M) via Ollama with GPU acceleration and real-time SSE token streaming.
- **Page-Preserving Hybrid RAG:** PyMuPDF extraction + configurable token-aware chunking (default 500 tokens / 100 overlap) + FAISS dense search + BM25Okapi lexical search fused with Reciprocal Rank Fusion (`k=60`).
- **Citation & PDF Evidence Viewer:** Every grounded response displays exact PDF page numbers, supporting passages, chunk metadata, and a clearly labelled **retrieval score (not factual confidence)**. Jump directly to the cited PDF page in one click.
- **Two-Layer Hallucination Prevention:** Pre-generation cosine-similarity refusal gate (`threshold = 0.28`) plus a strict grounded prompt that refuses out-of-document questions with an explicit message instead of guessing.
- **Modern Enterprise Dashboard:** Next.js 15 + TypeScript + Tailwind CSS UI with Light/Dark modes, live system telemetry (RAM/VRAM/latency), document upload/re-index/delete, Privacy Panel, and interactive Evaluation Dashboard.
- **Reproducible Evaluation Framework:** 25 verified questions (10 Easy, 10 Hard, 5 Out-of-Document) grounded in the official **157-page AICTE Model Curriculum for B.Tech in CSE (AI&DS)**, with Before-and-After comparison (Dense FAISS vs Hybrid RRF), charts, and 3-failure diagnostic reports.

---

## Hardware Evaluated On

- **OS:** Windows 11 Home (Build 26300)
- **CPU:** Intel Core i7-14650HX (24 logical threads)
- **RAM:** 15.73 GB
- **GPU:** NVIDIA GeForce RTX 4060 Laptop GPU (8 GB VRAM, CUDA 13.4)
- **Disk:** 1 TB NVMe (~600 GB free)

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Local LLM (<4B)** | `qwen2.5:3b` (Qwen2.5-3B-Instruct, 3.09B params, Q4_K_M) via **Ollama** |
| **Local Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` (384-dim, CPU) |
| **Vector & Lexical Retrieval** | **FAISS** (`IndexFlatIP`) + **rank-bm25** (`BM25Okapi`) + Reciprocal Rank Fusion |
| **PDF Processing** | **PyMuPDF** (`pymupdf`) |
| **Backend API** | **Python 3.13**, **FastAPI**, **Pydantic v2**, **SSE Streaming** |
| **Frontend UI** | **Next.js 15**, **React 19**, **TypeScript**, **Tailwind CSS**, **Recharts**, **Lucide** |
| **Evaluation & Reports** | **pytest**, **openpyxl**, **pandas**, **matplotlib**, **reportlab** |

---

## Project Structure

```text
Radient Project/
├── backend/
│   ├── api/            # FastAPI routes (chat, documents, system, evaluation)
│   ├── evaluation/     # Metrics & reproducible Baseline vs Improved runner
│   ├── ingestion/      # PyMuPDF parser, token-aware chunker, indexing service
│   ├── models/         # Pydantic schemas
│   ├── rag/            # Local embeddings, FAISS+BM25 store, retriever, Ollama client, pipeline
│   ├── config.py       # Central environment config
│   └── main.py         # FastAPI entry point
├── frontend/
│   ├── app/            # Next.js 15 App Router pages & globals
│   ├── components/     # Sidebar, ChatWorkspace, Dashboard, Documents, Evaluation, Privacy
│   └── lib/            # Shared TypeScript interfaces & API base URL
├── data/
│   ├── documents/      # Primary 157-page AICTE AI&DS PDF + user uploads
│   ├── evaluation/     # 25-question verified JSON dataset
│   └── vector_store/   # Local persisted FAISS index, embeddings, chunk metadata
├── research/
│   ├── university_research.xlsx       # Part C: 25 Indian private universities scored
│   ├── university_research.csv
│   └── university_research_report.md
├── results/
│   ├── baseline_results.csv / .json
│   ├── improved_results.csv / .json
│   ├── evaluation_results.xlsx
│   ├── experiment_summary.json
│   └── worst_failures.json
├── reports/
│   ├── evaluation_report.pdf
│   ├── experiment_comparison.pdf
│   ├── failure_analysis.pdf
│   └── *.png charts
├── demo/
│   ├── pitch_script.md                # Part D: 3-minute executive pitch
│   └── demo_checklist.md
├── docs/
│   └── architecture.md                # Mermaid architecture & sequence diagrams
├── scripts/
│   ├── generate_university_research.py
│   └── generate_reports.py
├── tests/
│   └── test_documind.py               # 10 unit, RAG, and API integration tests
├── requirements.txt
├── .env.example
└── LICENSE
```

---

## Quick Start (Under 10 Minutes After Model Download)

### Prerequisites
- Python 3.11+ (tested on Python 3.13.14)
- Node.js 20+ (tested on Node v26.4.0)
- [Ollama](https://ollama.com/download) installed locally

### 1. First-Time Local Model Setup (Separate Download Time)
*Note: Model download (~1.9 GB) and `all-MiniLM-L6-v2` (~90 MB) are one-time downloads.*

```powershell
# Start Ollama locally (or open the Ollama desktop app)
ollama serve

# Pull the <4B quantized open-source model
ollama pull qwen2.5:3b
```

### 2. Install Dependencies
```powershell
pip install -r requirements.txt
npm --prefix frontend install
copy .env.example .env
```

### 3. Start the Backend API (`http://localhost:8000`)
```powershell
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
On first launch, DocuMind automatically indexes `data/documents/AICTE_UG_CSE_AIDS_Model_Curriculum.pdf` (157 pages → 149 chunks) into `data/vector_store/`.

### 4. Start the Frontend (`http://localhost:3000`)
```powershell
npm --prefix frontend run dev
```

Open **`http://localhost:3000`** in your browser.

---

## Running Tests & Reproducing Experiments

### Run Unit & API Integration Tests
```powershell
python -m pytest -p no:faulthandler tests/test_documind.py -v
```
*(Note: `-p no:faulthandler` avoids a known Windows Python 3.13 FAISS DLL interaction during pytest collection.)*

### Reproduce Both Evaluation Experiments (25 Questions Each)
```powershell
python -m backend.evaluation.run_eval --mode both
python scripts/generate_reports.py
```

This regenerates:
- `results/baseline_results.csv` & `.json` (Dense FAISS only)
- `results/improved_results.csv` & `.json` (Hybrid Dense + BM25 + RRF)
- `results/evaluation_results.xlsx` (Comparison + full per-question sheets)
- `results/worst_failures.json` (3 worst genuine failures)
- `reports/evaluation_report.pdf`, `reports/experiment_comparison.pdf`, `reports/failure_analysis.pdf`

---

## Privacy Architecture

- **No Cloud LLM APIs:** The codebase calls only `http://localhost:11434` (local Ollama).
- **Local Embeddings:** `sentence-transformers/all-MiniLM-L6-v2` runs strictly on-device.
- **Local Persistence:** Uploaded PDFs stay in `data/documents/`; FAISS vectors & BM25 chunks stay in `data/vector_store/`.
- **Offline UI:** No Google Fonts or external CDN runtime dependencies.

See [`docs/architecture.md`](./docs/architecture.md) for full architecture and sequence diagrams.

---

## Troubleshooting

- **Model shows "Offline" in sidebar:** Ensure `ollama serve` is running and `ollama list` shows `qwen2.5:3b`.
- **Port 8000 or 3000 busy:** Stop any existing process or override `API_PORT` / `--port`.
- **FAISS DLL error on Windows pytest:** Run with `python -m pytest -p no:faulthandler`.
- **PDF viewer blank inside iframe:** Click **Open** in the Evidence Viewer to view the exact `#page=N` in a full browser tab.

---

## AI Tool Disclosure

AI-assisted development tools were used during implementation as permitted by the assignment guidelines. All architecture decisions, RAG pipeline mechanics, evaluation methodology, experiments, and failure analyses have been executed locally and verified against actual outputs.

## License

MIT License — see [LICENSE](./LICENSE).
