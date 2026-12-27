"use client";

import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  Send,
  Copy,
  Check,
  Trash2,
  FileText,
  ExternalLink,
  AlertTriangle,
  ShieldCheck,
  Sparkles,
  BookOpen,
  SlidersHorizontal,
  Loader2,
} from "lucide-react";
import { API_BASE, type ChatMessage, type Citation, type DocumentInfo } from "@/lib/types";

interface ChatWorkspaceProps {
  documents: DocumentInfo[];
  selectedDocId: string | null;
  onSelectDoc: (docId: string) => void;
  onQueryComplete: () => void;
}

const SAMPLE_QUESTIONS = [
  { label: "Easy · Credits", q: "What is the total number of credits proposed for the four-year B.Tech AI&DS program?" },
  { label: "Easy · ML Books", q: "What are the textbooks listed for the Machine Learning course (PC208)?" },
  { label: "Hard · AI vs ML", q: "Compare Introduction to AI (PC202), Machine Learning (PC208), and Applied AI (PC305) in credits, semester, and lab focus." },
  { label: "Out-of-Doc Test", q: "What is the annual revenue of Google in 2024?" },
];

export default function ChatWorkspace({
  documents,
  selectedDocId,
  onSelectDoc,
  onQueryComplete,
}: ChatWorkspaceProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [retrievalMode, setRetrievalMode] = useState<"hybrid" | "dense">("hybrid");
  const [topK, setTopK] = useState(5);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [activeCitations, setActiveCitations] = useState<Citation[]>([]);
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);
  const [viewerMode, setViewerMode] = useState<"passage" | "pdf">("passage");
  const [showSettings, setShowSettings] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const activeDoc = documents.find((d) => d.doc_id === selectedDocId) ?? documents[0];

  const handleCopy = async (id: string, text: string) => {
    await navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1600);
  };

  const sendQuestion = async (rawQuestion?: string) => {
    const question = (rawQuestion ?? input).trim();
    if (!question || isLoading) return;
    if (!activeDoc) {
      setErrorMsg("Please upload and index a PDF document first.");
      return;
    }

    setErrorMsg(null);
    setInput("");
    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      role: "user",
      content: question,
    };
    const asstId = `a-${Date.now()}`;
    const placeholder: ChatMessage = {
      id: asstId,
      role: "assistant",
      content: "",
      streaming: true,
    };
    setMessages((prev) => [...prev, userMsg, placeholder]);
    setIsLoading(true);

    try {
      const resp = await fetch(`${API_BASE}/api/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          doc_id: activeDoc.doc_id,
          top_k: topK,
          retrieval_mode: retrievalMode,
        }),
      });

      if (!resp.ok || !resp.body) {
        const errBody = await resp.json().catch(() => ({ detail: `HTTP ${resp.status}` }));
        throw new Error(errBody.detail || "Failed to contact local backend.");
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() || "";

        for (const chunk of events) {
          const lines = chunk.split("\n");
          let eventType = "message";
          let dataRaw = "";
          for (const line of lines) {
            if (line.startsWith("event:")) eventType = line.slice(6).trim();
            if (line.startsWith("data:")) dataRaw += line.slice(5).trim();
          }
          if (!dataRaw) continue;
          const payload = JSON.parse(dataRaw);

          if (eventType === "metadata") {
            const cites: Citation[] = payload.citations || [];
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId
                  ? {
                      ...m,
                      citations: cites,
                      is_refusal: payload.is_refusal,
                      refusal_reason: payload.refusal_reason,
                      retrieval_ms: payload.retrieval_ms,
                      max_dense_score: payload.max_dense_score,
                      retrieval_mode: payload.retrieval_mode,
                      model: payload.model,
                    }
                  : m
              )
            );
            if (cites.length > 0) {
              setActiveCitations(cites);
              setSelectedCitation(cites[0]);
            }
          } else if (eventType === "token") {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId ? { ...m, content: m.content + (payload.text || "") } : m
              )
            );
          } else if (eventType === "done") {
            const finalCites: Citation[] = payload.citations || [];
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId
                  ? {
                      ...m,
                      content: payload.answer ?? m.content,
                      citations: finalCites,
                      is_refusal: payload.is_refusal,
                      refusal_reason: payload.refusal_reason,
                      latency_ms: payload.latency_ms,
                      retrieval_ms: payload.retrieval_ms,
                      generation_ms: payload.generation_ms,
                      streaming: false,
                    }
                  : m
              )
            );
            setActiveCitations(finalCites);
            setSelectedCitation(finalCites[0] ?? null);
          } else if (eventType === "error") {
            throw new Error(payload.detail || "Local LLM error");
          }
        }
      }
      onQueryComplete();
    } catch (err) {
      const msg = err instanceof Error ? err.message : "Unknown error";
      setErrorMsg(msg);
      setMessages((prev) =>
        prev.map((m) =>
          m.id === asstId
            ? {
                ...m,
                content: `Unable to generate answer: ${msg}`,
                streaming: false,
                is_refusal: true,
              }
            : m
        )
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-full min-h-0 flex-1 overflow-hidden">
      {/* Left: Chat pane */}
      <div className="flex min-w-0 flex-1 flex-col border-r border-slate-200 dark:border-slate-800">
        {/* Header bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-5 py-3 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-3 min-w-0">
            <FileText className="h-4 w-4 shrink-0 text-indigo-600 dark:text-indigo-400" />
            <select
              value={activeDoc?.doc_id || ""}
              onChange={(e) => onSelectDoc(e.target.value)}
              className="max-w-xs truncate rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
            >
              {documents.length === 0 && <option value="">No documents indexed</option>}
              {documents.map((doc) => (
                <option key={doc.doc_id} value={doc.doc_id}>
                  {doc.filename} ({doc.page_count}p)
                </option>
              ))}
            </select>
            <span className="hidden rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-600 sm:inline dark:bg-slate-800 dark:text-slate-300">
              {retrievalMode === "hybrid" ? "Hybrid (Dense + BM25 RRF)" : "Dense FAISS"} · Top-{topK}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowSettings((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-900"
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              Retrieval
            </button>
            {messages.length > 0 && (
              <button
                onClick={() => {
                  setMessages([]);
                  setActiveCitations([]);
                  setSelectedCitation(null);
                  setErrorMsg(null);
                }}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-900"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Clear
              </button>
            )}
          </div>
        </div>

        {/* Retrieval settings popover strip */}
        {showSettings && (
          <div className="flex flex-wrap items-center gap-6 border-b border-slate-200 bg-slate-50 px-5 py-2.5 text-xs dark:border-slate-800 dark:bg-slate-900/60">
            <div className="flex items-center gap-2">
              <span className="font-medium text-slate-600 dark:text-slate-300">Strategy:</span>
              <button
                onClick={() => setRetrievalMode("hybrid")}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  retrievalMode === "hybrid"
                    ? "bg-indigo-600 text-white"
                    : "bg-white text-slate-600 border border-slate-200 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300"
                }`}
              >
                Hybrid RRF
              </button>
              <button
                onClick={() => setRetrievalMode("dense")}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  retrievalMode === "dense"
                    ? "bg-indigo-600 text-white"
                    : "bg-white text-slate-600 border border-slate-200 dark:bg-slate-800 dark:border-slate-700 dark:text-slate-300"
                }`}
              >
                Dense FAISS
              </button>
            </div>
            <div className="flex items-center gap-2">
              <span className="font-medium text-slate-600 dark:text-slate-300">Top-K:</span>
              <input
                type="range"
                min={2}
                max={8}
                value={topK}
                onChange={(e) => setTopK(Number(e.target.value))}
                className="accent-indigo-600"
              />
              <span className="font-mono font-semibold text-slate-800 dark:text-slate-200">{topK}</span>
            </div>
          </div>
        )}

        {/* Message stream */}
        <div className="subtle-scroll flex-1 overflow-y-auto px-5 py-6">
          {messages.length === 0 ? (
            <div className="mx-auto flex max-w-2xl flex-col items-center justify-center py-10 text-center">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
                <Sparkles className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
              </div>
              <h2 className="mt-4 text-lg font-semibold tracking-tight text-slate-900 dark:text-white">
                Ask grounded questions privately
              </h2>
              <p className="mt-1.5 max-w-md text-sm text-slate-500 dark:text-slate-400">
                Every answer is retrieved and generated locally with exact PDF page citations.
                If evidence is missing, DocuMind explicitly refuses instead of guessing.
              </p>

              <div className="mt-6 grid w-full grid-cols-1 gap-2.5 sm:grid-cols-2">
                {SAMPLE_QUESTIONS.map((item) => (
                  <button
                    key={item.q}
                    onClick={() => sendQuestion(item.q)}
                    className="group rounded-xl border border-slate-200 bg-white p-3.5 text-left transition hover:border-indigo-300 hover:shadow-sm dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-700"
                  >
                    <div className="text-[11px] font-semibold uppercase tracking-wide text-indigo-600 dark:text-indigo-400">
                      {item.label}
                    </div>
                    <div className="mt-1 text-xs leading-relaxed text-slate-700 dark:text-slate-300">
                      {item.q}
                    </div>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-5">
              {messages.map((msg) => (
                <div key={msg.id} className={msg.role === "user" ? "flex justify-end" : "flex justify-start"}>
                  {msg.role === "user" ? (
                    <div className="max-w-[82%] rounded-2xl rounded-tr-sm bg-slate-900 px-4 py-2.5 text-sm text-white dark:bg-indigo-600">
                      {msg.content}
                    </div>
                  ) : (
                    <div
                      className={`w-full max-w-[95%] rounded-2xl rounded-tl-sm border p-4 ${
                        msg.is_refusal
                          ? "border-amber-200 bg-amber-50/70 dark:border-amber-900/60 dark:bg-amber-950/25"
                          : "border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900"
                      }`}
                    >
                      <div className="mb-2 flex items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          {msg.is_refusal ? (
                            <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-medium text-amber-800 dark:bg-amber-900/60 dark:text-amber-300">
                              <AlertTriangle className="h-3 w-3" />
                              Hallucination Gate · Refused
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300">
                              <ShieldCheck className="h-3 w-3" />
                              Document-Grounded
                            </span>
                          )}
                          {msg.streaming && (
                            <Loader2 className="h-3.5 w-3.5 animate-spin text-indigo-500" />
                          )}
                        </div>
                        {!msg.streaming && msg.content && (
                          <button
                            onClick={() => handleCopy(msg.id, msg.content)}
                            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800"
                          >
                            {copiedId === msg.id ? (
                              <>
                                <Check className="h-3 w-3 text-emerald-600" /> Copied
                              </>
                            ) : (
                              <>
                                <Copy className="h-3 w-3" /> Copy
                              </>
                            )}
                          </button>
                        )}
                      </div>

                      <div className="prose prose-sm max-w-none text-slate-800 dark:prose-invert dark:text-slate-200 leading-relaxed">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {msg.content || (msg.streaming ? "Retrieving local passages..." : "")}
                        </ReactMarkdown>
                      </div>

                      {msg.refusal_reason && (
                        <p className="mt-2 border-t border-amber-200/70 pt-2 text-[11px] text-amber-700 dark:border-amber-900/50 dark:text-amber-400">
                          Reason: {msg.refusal_reason}
                        </p>
                      )}

                      {/* Inline citation pills */}
                      {msg.citations && msg.citations.length > 0 && (
                        <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-2.5 dark:border-slate-800">
                          <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                            Sources:
                          </span>
                          {msg.citations.map((c) => (
                            <button
                              key={c.chunk_id}
                              onClick={() => {
                                setActiveCitations(msg.citations || []);
                                setSelectedCitation(c);
                              }}
                              className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium transition ${
                                selectedCitation?.chunk_id === c.chunk_id
                                  ? "border-indigo-500 bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300"
                                  : "border-slate-200 bg-slate-50 text-slate-700 hover:border-indigo-300 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
                              }`}
                            >
                              p.{c.page_number}
                              <span className="font-mono text-[10px] text-slate-400">
                                {c.retrieval_score.toFixed(2)}
                              </span>
                            </button>
                          ))}
                        </div>
                      )}

                      {/* Timing footer */}
                      {!msg.streaming && msg.latency_ms !== undefined && (
                        <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[10px] font-mono text-slate-400">
                          <span>Total {(msg.latency_ms / 1000).toFixed(2)}s</span>
                          {msg.retrieval_ms !== undefined && <span>Retrieval {msg.retrieval_ms.toFixed(0)}ms</span>}
                          {msg.generation_ms !== undefined && msg.generation_ms > 0 && (
                            <span>LLM {(msg.generation_ms / 1000).toFixed(2)}s</span>
                          )}
                          {msg.max_dense_score !== undefined && (
                            <span>Max Dense Sim {msg.max_dense_score.toFixed(3)}</span>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}
              <div ref={endRef} />
            </div>
          )}
        </div>

        {/* Input box */}
        <div className="border-t border-slate-200 bg-white px-5 py-3.5 dark:border-slate-800 dark:bg-slate-950">
          {errorMsg && (
            <p className="mb-2 text-xs text-rose-600 dark:text-rose-400">{errorMsg}</p>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendQuestion();
            }}
            className="mx-auto flex max-w-3xl items-center gap-2 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 focus-within:border-indigo-500 focus-within:bg-white dark:border-slate-700 dark:bg-slate-900 dark:focus-within:bg-slate-900"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                activeDoc
                  ? `Ask anything about ${activeDoc.filename}...`
                  : "Upload a PDF document to start..."
              }
              disabled={isLoading || !activeDoc}
              className="flex-1 bg-transparent text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none dark:text-white"
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim() || !activeDoc}
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900 text-white transition hover:bg-indigo-600 disabled:opacity-40 dark:bg-indigo-600 dark:hover:bg-indigo-500"
            >
              {isLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            </button>
          </form>
        </div>
      </div>

      {/* Right: Citation & Evidence Viewer */}
      <div className="hidden w-[410px] shrink-0 flex-col bg-slate-50/70 lg:flex dark:bg-slate-950/60">
        <div className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-950">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-800 dark:text-slate-200">
              Evidence Viewer
            </h3>
          </div>
          {selectedCitation && (
            <div className="flex items-center gap-1 rounded-lg bg-slate-100 p-0.5 text-[11px] dark:bg-slate-800">
              <button
                onClick={() => setViewerMode("passage")}
                className={`rounded-md px-2 py-0.5 font-medium ${
                  viewerMode === "passage"
                    ? "bg-white text-slate-900 shadow-sm dark:bg-slate-900 dark:text-white"
                    : "text-slate-500 dark:text-slate-400"
                }`}
              >
                Passage
              </button>
              <button
                onClick={() => setViewerMode("pdf")}
                className={`rounded-md px-2 py-0.5 font-medium ${
                  viewerMode === "pdf"
                    ? "bg-white text-slate-900 shadow-sm dark:bg-slate-900 dark:text-white"
                    : "text-slate-500 dark:text-slate-400"
                }`}
              >
                PDF Page
              </button>
            </div>
          )}
        </div>

        {activeCitations.length === 0 ? (
          <div className="flex flex-1 flex-col items-center justify-center p-6 text-center">
            <BookOpen className="h-8 w-8 text-slate-300 dark:text-slate-700" />
            <p className="mt-3 text-xs font-medium text-slate-600 dark:text-slate-400">
              No active citations
            </p>
            <p className="mt-1 text-[11px] text-slate-400 dark:text-slate-500">
              Retrieved passages, PDF page numbers, and retrieval scores (not factual confidence)
              will appear here.
            </p>
          </div>
        ) : (
          <div className="flex min-h-0 flex-1 flex-col">
            {/* Ranked list */}
            <div className="subtle-scroll max-h-56 overflow-y-auto border-b border-slate-200 p-3 space-y-2 dark:border-slate-800">
              {activeCitations.map((c) => {
                const active = selectedCitation?.chunk_id === c.chunk_id;
                return (
                  <button
                    key={c.chunk_id}
                    onClick={() => setSelectedCitation(c)}
                    className={`w-full rounded-lg border p-2.5 text-left transition ${
                      active
                        ? "border-indigo-500 bg-white shadow-sm dark:bg-slate-900"
                        : "border-slate-200 bg-white/60 hover:bg-white dark:border-slate-800 dark:bg-slate-900/40"
                    }`}
                  >
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="font-semibold text-slate-800 dark:text-slate-200">
                        #{c.rank} · PDF Page {c.page_number}
                      </span>
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                        Score {c.retrieval_score.toFixed(3)}
                      </span>
                    </div>
                    <p className="mt-1 line-clamp-2 text-[11px] text-slate-500 dark:text-slate-400">
                      {c.passage}
                    </p>
                  </button>
                );
              })}
            </div>

            {/* Detail view */}
            {selectedCitation && (
              <div className="flex min-h-0 flex-1 flex-col p-3">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="truncate text-xs font-semibold text-slate-900 dark:text-white">
                      {selectedCitation.document_name}
                    </div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">
                      PDF Page {selectedCitation.page_number} · Retrieval score (not factual confidence):{" "}
                      <span className="font-mono">{selectedCitation.retrieval_score.toFixed(4)}</span>
                    </div>
                  </div>
                  <a
                    href={`${API_BASE}/api/documents/${selectedCitation.doc_id}/file#page=${selectedCitation.page_number}`}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex shrink-0 items-center gap-1 rounded-md border border-slate-200 bg-white px-2 py-1 text-[11px] font-medium text-indigo-600 hover:bg-indigo-50 dark:border-slate-700 dark:bg-slate-900 dark:text-indigo-400"
                  >
                    Open <ExternalLink className="h-3 w-3" />
                  </a>
                </div>

                {viewerMode === "passage" ? (
                  <div className="subtle-scroll flex-1 overflow-y-auto rounded-lg border border-slate-200 bg-white p-3.5 text-xs leading-relaxed text-slate-700 whitespace-pre-wrap dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300">
                    {selectedCitation.passage}
                    <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-2.5 text-[10px] font-mono text-slate-400 dark:border-slate-800">
                      <span>Chunk: {selectedCitation.chunk_id}</span>
                      <span>Method: {selectedCitation.retrieval_method}</span>
                      {selectedCitation.dense_score !== null && (
                        <span>Dense: {selectedCitation.dense_score.toFixed(4)}</span>
                      )}
                      {selectedCitation.bm25_score !== null && (
                        <span>BM25: {selectedCitation.bm25_score.toFixed(2)}</span>
                      )}
                    </div>
                  </div>
                ) : (
                  <iframe
                    key={`${selectedCitation.doc_id}-${selectedCitation.page_number}`}
                    src={`${API_BASE}/api/documents/${selectedCitation.doc_id}/file#page=${selectedCitation.page_number}`}
                    title={`PDF Page ${selectedCitation.page_number}`}
                    className="flex-1 w-full rounded-lg border border-slate-200 bg-white dark:border-slate-800"
                  />
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
