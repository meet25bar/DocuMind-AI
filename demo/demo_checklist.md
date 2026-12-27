# DocuMind AI — Live Demo Recording Checklist

Use this checklist before recording the 3-minute demo or presenting live to interviewers.

## Pre-Demo Environment Check (5 minutes before)
- [ ] Confirm Ollama is running locally (`ollama list` shows `qwen2.5:3b`).
- [ ] Pre-warm `qwen2.5:3b` with one quick query so the first live question has zero cold-start delay.
- [ ] Confirm backend is running on `http://localhost:8000` (`/api/system/health` returns `{"status": "ok"}`).
- [ ] Confirm frontend is running on `http://localhost:3000` and loads cleanly with zero console errors.
- [ ] Close heavy background browser tabs/apps to keep RAM free and fan noise low.
- [ ] Toggle Light or Dark mode to match recording lighting (Light mode is crisp for screen sharing).
- [ ] Set browser zoom to `100%` (1920×1080 or 1440×900 recommended).

## During the 3-Minute Demo
- [ ] Show the **Dashboard** tab briefly (local model name, `<4B` parameter badge, GPU/RAM, 157 indexed pages).
- [ ] Show the **Documents** tab (point out `AICTE_UG_CSE_AIDS_Model_Curriculum.pdf`, 157 pages ≥ 40 minimum, and the drag-and-drop uploader).
- [ ] Run **1 Easy factual question** (e.g., total credits or PC208 textbooks) — highlight streaming response.
- [ ] Run **1 Hard multi-page question** (e.g., compare PC202 vs PC208 vs PC305).
- [ ] Click a citation chip and switch the Evidence Viewer to **PDF Page** (and/or click **Open**).
- [ ] Explicitly point out that the score is labelled **retrieval score (not factual confidence)**.
- [ ] Run **1 Out-of-Document question** (*"What is the annual revenue of Google in 2024?"*) and show the amber **Hallucination Gate · Refused** banner.
- [ ] Open the **Privacy** tab to show zero external LLM API calls and local storage paths.
- [ ] Open the **Evaluation** tab to show Experiment 1 vs Experiment 2 comparison table, charts, and 3 worst failures.

## Honest Disclosure Reminder
- [ ] Do not quote invented cost savings or accuracy numbers — read only actual values shown in the Evaluation tab.
- [ ] Acknowledge AI coding assistance honestly as permitted by the assignment guidelines, and be ready to explain the RAG architecture, chunking, RRF fusion, threshold gate, and failure analysis directly.
