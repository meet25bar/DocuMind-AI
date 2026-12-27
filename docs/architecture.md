# DocuMind AI — System Architecture Documentation

## 1. End-to-End Architecture Diagram

All processing, indexing, embedding, retrieval, and language-model generation occur strictly inside the **Local Machine Boundary** with zero outbound calls to external LLM APIs or cloud vector databases.

```mermaid
flowchart TD
    subgraph UI["Frontend — Next.js 15 + TypeScript + Tailwind CSS (localhost:3000)"]
        A1["Document Upload UI"]
        A2["Streaming Chat Interface"]
        A3["Citation & PDF Evidence Viewer"]
        A4["Dashboard, Evaluation & Privacy Panels"]
    end

    subgraph API["Backend — FastAPI + Python 3.13 (localhost:8000)"]
        B1["PDF Validation & PyMuPDF Extractor"]
        B2["Text Cleaner & Page-Preserving Chunker\n(500 tokens / 100 overlap)"]
        B3["Local Embedding Engine\nsentence-transformers/all-MiniLM-L6-v2"]
        B4["Hybrid Retriever\nFAISS Dense + BM25Okapi + RRF (k=60)"]
        B5["Grounding & Hallucination Gate\n(Cosine Threshold + Strict Refusal Prompt)"]
        B6["RAG Orchestrator & SSE Streamer"]
    end

    subgraph RUNTIME["Local LLM Runtime (localhost:11434)"]
        C1["Ollama Server"]
        C2["Qwen2.5-3B-Instruct\n3.09B params · Q4_K_M"]
    end

    subgraph STORAGE["Local Disk Storage Boundary"]
        D1[("data/documents/\nUploaded PDFs")]
        D2[("data/vector_store/\nindex.faiss · embeddings.npy · chunks.json")]
        D3[("results/\nCSV · JSON · XLSX Benchmarks")]
    end

    A1 -->|"Multipart PDF"| B1
    B1 --> D1
    B1 --> B2 --> B3 --> D2
    A2 -->|"POST /api/chat/stream"| B6
    B6 --> B4
    D2 --> B4
    B4 -->|"Top-K Chunks + PDF Pages"| B5
    B5 -->|"Grounded Prompt"| C1 --> C2
    C2 -->|"Streamed Tokens"| B6
    B6 -->|"SSE Events + Citations"| A2
    B6 --> A3
    D1 -->|"Serve PDF #page=N"| A3
    D3 --> A4
```

## 2. Query Processing Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant FE as Next.js Frontend
    participant BE as FastAPI Backend
    participant VS as FAISS + BM25 Store
    participant EM as all-MiniLM-L6-v2 (CPU)
    participant OL as Ollama (qwen2.5:3b)

    User->>FE: Submit question
    FE->>BE: POST /api/chat/stream (question, doc_id, top_k, mode)
    BE->>EM: Encode query (384-d normalized vector)
    EM-->>BE: Query embedding
    BE->>VS: Dense FAISS search + BM25Okapi lexical search
    VS-->>BE: Reciprocal Rank Fusion top-K chunks (with page metadata)

    alt max_dense_score < threshold (0.28)
        BE-->>FE: SSE metadata (is_refusal=true) + exact refusal message
        FE-->>User: Display Hallucination Gate refusal banner
    else max_dense_score >= threshold
        BE-->>FE: SSE metadata (citations, page numbers, retrieval scores)
        BE->>OL: POST /api/chat (system prompt + grounded context, stream=true)
        loop Token stream
            OL-->>BE: Token chunk
            BE-->>FE: SSE event: token
            FE-->>User: Render streamed answer
        end
        BE-->>FE: SSE event: done (latency, RAM, post-generation refusal check)
        FE-->>User: Enable Citation & PDF Page Viewer
    end
```

## 3. Component Selection Rationale

| Component | Choice | Why Selected |
|---|---|---|
| **Local LLM** | `qwen2.5:3b` (Q4_K_M, ~3.09B params) | Strong instruction following and factual extraction under the 4B limit; fits comfortably inside 8 GB RTX 4060 VRAM (~2 GB) and 16 GB system RAM with fast streaming inference. |
| **LLM Runtime** | Ollama (`localhost:11434`) | Zero-friction local CUDA acceleration on Windows, simple `/api/chat` streaming, built-in `/api/ps` memory inspection, and single-command reproducibility (`ollama pull qwen2.5:3b`). |
| **Embeddings** | `sentence-transformers/all-MiniLM-L6-v2` | Lightweight (~90 MB), fast on CPU, 384-d normalized embeddings, strong semantic recall, widely benchmarked for local RAG. |
| **Vector Store** | FAISS `IndexFlatIP` | Exact inner-product search equals cosine similarity on normalized vectors; zero external DB daemon; trivial local persistence. |
| **Lexical Retrieval** | `rank_bm25` (`BM25Okapi`) | Complements dense embeddings for exact course codes (`PC208`, `BS104`, `EEC402`), textbook authors, and technical acronyms via Reciprocal Rank Fusion. |
| **PDF Extraction** | PyMuPDF (`pymupdf`) | Fast, reliable text extraction with exact 1-based PDF page preservation across 150+ page academic documents. |
| **Backend** | FastAPI + Pydantic v2 | Clean async/SSE streaming, strict input validation, modular routers, automatic OpenAPI docs at `/docs`. |
| **Frontend** | Next.js 15 + TypeScript + Tailwind CSS | Modern enterprise workspace UX, Recharts evaluation visualizations, light/dark mode, and 100% offline-safe system font stack. |

## 4. Hallucination Prevention Strategy (Two-Layer Defense)

1. **Layer 1 — Pre-Generation Retrieval Gate:** Before calling the LLM, the pipeline checks `max_dense_score` against `SIMILARITY_REFUSAL_THRESHOLD` (`0.28`). Queries unrelated to the indexed document (e.g., *"What is the annual revenue of Google?"*) are blocked before generation even runs, saving compute and guaranteeing zero fabricated output.
2. **Layer 2 — Grounded System Prompt & Post-Check:** When passages pass the threshold, the prompt explicitly forbids outside knowledge, mandates `[Page X]` inline citations, and instructs an exact refusal phrase if the passages lack the answer. A post-generation check strips citations and surfaces the refusal badge whenever refusal markers appear.

## 5. Privacy & Security Boundaries

- **No Cloud LLM SDK Calls:** Zero OpenAI, Anthropic, or Gemini client calls exist in the RAG pipeline.
- **Offline Build:** Frontend uses local system fonts rather than remote Google Fonts requests.
- **Local Files Only:** All PDFs reside in `data/documents/`; vector indexes reside in `data/vector_store/`.
- **Honest Score Labelling:** Retrieval scores in the UI are explicitly labelled as *retrieval scores (not factual confidence)*.
