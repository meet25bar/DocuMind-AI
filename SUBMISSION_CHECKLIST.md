# Final Submission Checklist — Reducate.ai / Planto.ai Assignment

## Core Technical Requirements
- [x] Runs 100% locally on laptop (Windows 11, i7-14650HX, 16 GB RAM, RTX 4060 8 GB)
- [x] Zero paid LLM APIs / zero cloud-hosted LLM inference
- [x] Open-source LLM strictly under 4B parameters (`qwen2.5:3b`, 3.09B params, Q4_K_M via Ollama)
- [x] Local embedding model (`sentence-transformers/all-MiniLM-L6-v2`)
- [x] Local vector + lexical store (`FAISS IndexFlatIP` + `BM25Okapi`)
- [x] Authentic primary evaluation document ≥ 40 pages (**157 pages** — official AICTE UG CSE AI&DS Model Curriculum PDF)
- [x] Page-level citations + PDF evidence viewer (scores clearly labelled as *retrieval scores*, not factual confidence)
- [x] Explicit hallucination prevention & refusal mechanism (5/5 OOD questions correctly refused, 0% OOD hallucination rate)

## Deliverables Verified
- [x] **Working Full-Stack App:** FastAPI backend (`backend/`) + Next.js 15 TypeScript/Tailwind frontend (`frontend/`, builds cleanly offline)
- [x] **Automated Tests:** 10/10 pytest unit, RAG, and API integration tests passing (`tests/test_documind.py`)
- [x] **25-Question Evaluation Dataset:** `data/evaluation/evaluation_dataset.json` (10 Easy, 10 Hard, 5 Out-of-Document)
- [x] **Genuine Evaluation Results:** `results/baseline_results.csv`, `results/improved_results.csv`, `results/evaluation_results.xlsx`, `results/experiment_summary.json`
- [x] **Before-and-After Experiment:** Dense FAISS vs Hybrid (Dense + BM25 + RRF), 1 variable changed (`MRR: 0.6542 → 0.8292`, `R@5: 0.5838 → 0.6773`, `P@5: 0.2800 → 0.3700`, `Strict Acc: 64.0% → 68.0%`)
- [x] **Three Worst Failures Analysis:** `results/worst_failures.json` + `reports/failure_analysis.pdf`
- [x] **PDF Reports & Charts:** `reports/evaluation_report.pdf`, `reports/experiment_comparison.pdf`, `reports/failure_analysis.pdf`, `reports/comparison_metrics.png`, `reports/category_and_latency.png`
- [x] **Part C — 25 Private Indian Universities:** `research/university_research.xlsx`, `research/university_research.csv`, `research/university_research_report.md`
- [x] **Part D — 3-Minute Pitch & Demo Video:** https://youtu.be/Rw6aVfYAhbA (`demo/pitch_script.md`, `demo/demo_checklist.md`)
- [x] **2-Minute Video Interview / Intro:** https://youtu.be/aD99rinBZe0
- [x] **One-Page Note (Tools, Time Spent, Week 1 Plan):** `docs/one_page_note.md`
- [x] **Architecture & Sequence Diagrams:** `docs/architecture.md`
- [x] **GitHub-Ready README, LICENSE, `.env.example`, `.gitignore`:** All present at repository root
