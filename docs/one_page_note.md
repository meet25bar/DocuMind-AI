# One-Page Submission Note — DocuMind AI

**Candidate:** Meet Barot  
**Assignment:** AI & Data Science Intern — Assignment 1 (Reducate.ai / Planto.ai)  
**Project:** DocuMind AI — Private On-Device Document Intelligence Assistant  
**Repository:** https://github.com/meet25bar/DocuMind-AI  
**Demo & Pitch Video:** https://youtu.be/Rw6aVfYAhbA  
**2-Minute Intro / Interview Video:** https://youtu.be/aD99rinBZe0  

---

## 1. Tools & Technologies Used

| Category | Tools Selected | Purpose |
|---|---|---|
| **Local LLM (<4B)** | **Ollama 0.40.26** + **`qwen2.5:3b`** (3.09B, Q4_K_M) | 100% on-device inference with CUDA acceleration (~2.06 GB VRAM on RTX 4060 8 GB) and zero cloud API calls |
| **Embeddings & Retrieval** | **`sentence-transformers/all-MiniLM-L6-v2`**, **FAISS (`IndexFlatIP`)**, **`rank-bm25` (`BM25Okapi`)** | Local 384-d embeddings, dense vector search, lexical search, and Reciprocal Rank Fusion (`k=60`) |
| **Document Ingestion** | **PyMuPDF (`pymupdf`)** | Fast extraction of the 157-page official AICTE AI&DS Model Curriculum PDF with exact page tracking |
| **Backend & Testing** | **Python 3.13**, **FastAPI**, **Pydantic v2**, **psutil**, **pytest** | REST + SSE streaming endpoints, input validation, live RAM/VRAM telemetry, 10 automated unit/integration tests |
| **Frontend UI** | **Next.js 15**, **React 19**, **TypeScript**, **Tailwind CSS**, **Recharts**, **Lucide** | Modern enterprise UI (Ask AI, Evidence Viewer, Dashboard, Documents, Evaluation, Privacy) built offline |
| **Evaluation & Research** | **openpyxl**, **pandas**, **matplotlib**, **reportlab** | Reproducible 25-question benchmark spreadsheets, charts, PDF reports, and 25-university scoring workbook |
| **Development Tools** | **Git / GitHub CLI (`gh`)**, **AI Coding Assistant** | Rapid scaffolding, debugging, and documentation review (disclosed transparently; all tests, models, and metrics executed locally) |

---

## 2. Approximate Time Spent

*(Total focused session time — update exact personal hours before final submission if you spent additional review/recording time.)*

| Phase | Focus Area | Approx. Effort |
|---|---|---:|
| Environment & Data | Hardware check, Ollama setup, `qwen2.5:3b` pull, sourcing & verifying 157-page AICTE PDF | ~25% |
| RAG Backend & Tests | PyMuPDF ingestion, chunking, FAISS + BM25 RRF, Ollama streaming, refusal gate, pytest suite | ~25% |
| Frontend Product UI | Next.js 15 workspace, split Chat + PDF Evidence Viewer, Dashboard, Documents, Evaluation, Privacy | ~20% |
| Evaluation & Iteration | Building 25 verified Q&As, prompt recency-bias fix, running Baseline & Improved 50-query suite, PDF reports | ~15% |
| Part C & Part D Prep | Researching/scoring 25 private Indian universities, architecture docs, README, pitch script & recording | ~15% |

**Key Engineering Learning:** In our first 50-query evaluation, quoting the refusal sentence verbatim at the end of the user prompt caused `qwen2.5:3b` recency bias (over-refusing clear answers like `163 credits` on Page 15). Refining the prompt removed those false refusals while preserving **5/5 (100%) out-of-document refusals**, and re-running both experiments under identical settings produced honest, reproducible results (`MRR 0.6542 → 0.8292`, `Recall@5 0.5838 → 0.6773`, `Weighted Accuracy 70.0% → 72.0%`).

---

## 3. What I Would Build in Week One With Your Team

If I join the team, my Week 1 focus would be shipping measurable improvements directly grounded in the **three worst failures** (`E04`, `H05`, `H02`) and institutional readiness:

1. **Fix Multi-Page Retrieval & Table Alignment (Days 1–2):** Replace naive page-only chunking with **structure/table-aware chunking** (using `pdfplumber`/layout blocks for semester tables and course-code headers) and add a **lightweight local cross-encoder reranker** (e.g., `ms-marco-MiniLM-L-6-v2`) over Top-20 hybrid candidates to capture missed tables like `E04` (Page 25) and `H05` (Pages 25–27).
2. **Multi-Query Decomposition for Synthesis (Day 3):** For comparative questions like `H02` (`BS103` vs. `BS104` vs. `BS201`), split the query into per-entity sub-queries before fusing results so every course's syllabus page enters the prompt context.
3. **Production Campus Pilot Polish (Days 4–5):** Add **multi-document collections** (separate silos for regulations, syllabi, NAAC reports), **automated citation-faithfulness checks** (verifying every inline `[Page X]` quote exists in that page's text), and **Docker Compose + role-based access** so a university IT team can deploy one private instance on a single campus GPU node in minutes.
