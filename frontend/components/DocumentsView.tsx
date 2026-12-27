"use client";

import { useState, useRef } from "react";
import {
  UploadCloud,
  FileText,
  Trash2,
  RefreshCw,
  CheckCircle2,
  AlertCircle,
  Loader2,
  ExternalLink,
} from "lucide-react";
import { API_BASE, type DocumentInfo } from "@/lib/types";

interface DocumentsViewProps {
  documents: DocumentInfo[];
  onRefresh: () => void;
  onSelectForChat: (docId: string) => void;
}

export default function DocumentsView({
  documents,
  onRefresh,
  onSelectForChat,
}: DocumentsViewProps) {
  const fileRef = useRef<HTMLInputElement>(null);
  const [chunkSize, setChunkSize] = useState(500);
  const [chunkOverlap, setChunkOverlap] = useState(100);
  const [require40Pages, setRequire40Pages] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [busyDocId, setBusyDocId] = useState<string | null>(null);
  const [message, setMessage] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  const handleUpload = async (file: File) => {
    setMessage(null);
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("chunk_size_tokens", String(chunkSize));
      form.append("chunk_overlap_tokens", String(chunkOverlap));
      form.append("require_min_pages", String(require40Pages));

      const resp = await fetch(`${API_BASE}/api/documents/upload`, {
        method: "POST",
        body: form,
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Upload failed.");
      setMessage({
        type: "ok",
        text: `Indexed "${data.filename}" (${data.page_count} pages, ${data.chunk_count} chunks).`,
      });
      onRefresh();
    } catch (err) {
      setMessage({
        type: "err",
        text: err instanceof Error ? err.message : "Upload failed.",
      });
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const handleReindex = async (doc: DocumentInfo) => {
    setBusyDocId(doc.doc_id);
    setMessage(null);
    try {
      const resp = await fetch(`${API_BASE}/api/documents/${doc.doc_id}/reindex`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          chunk_size_tokens: chunkSize,
          chunk_overlap_tokens: chunkOverlap,
        }),
      });
      const data = await resp.json();
      if (!resp.ok) throw new Error(data.detail || "Re-index failed.");
      setMessage({
        type: "ok",
        text: `Re-indexed "${data.filename}" with ${chunkSize}/${chunkOverlap} tokens (${data.chunk_count} chunks).`,
      });
      onRefresh();
    } catch (err) {
      setMessage({ type: "err", text: err instanceof Error ? err.message : "Re-index failed." });
    } finally {
      setBusyDocId(null);
    }
  };

  const handleDelete = async (doc: DocumentInfo) => {
    if (!confirm(`Remove "${doc.filename}" from the local vector index?`)) return;
    setBusyDocId(doc.doc_id);
    try {
      const resp = await fetch(`${API_BASE}/api/documents/${doc.doc_id}`, {
        method: "DELETE",
      });
      if (!resp.ok) {
        const d = await resp.json().catch(() => ({}));
        throw new Error(d.detail || "Delete failed.");
      }
      setMessage({ type: "ok", text: `Removed "${doc.filename}" from local index.` });
      onRefresh();
    } catch (err) {
      setMessage({ type: "err", text: err instanceof Error ? err.message : "Delete failed." });
    } finally {
      setBusyDocId(null);
    }
  };

  return (
    <div className="subtle-scroll h-full overflow-y-auto p-6 lg:p-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white">
            Document Library
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Upload PDFs to parse, chunk, embed locally, and index into FAISS + BM25.
          </p>
        </div>

        {/* Upload panel */}
        <div className="panel-card p-6">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 mb-4">
            <label className="text-xs">
              <span className="font-medium text-slate-700 dark:text-slate-300">
                Chunk Size (tokens)
              </span>
              <input
                type="number"
                min={100}
                max={1500}
                value={chunkSize}
                onChange={(e) => setChunkSize(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs dark:border-slate-700 dark:bg-slate-950"
              />
            </label>
            <label className="text-xs">
              <span className="font-medium text-slate-700 dark:text-slate-300">
                Chunk Overlap (tokens)
              </span>
              <input
                type="number"
                min={0}
                max={500}
                value={chunkOverlap}
                onChange={(e) => setChunkOverlap(Number(e.target.value))}
                className="mt-1 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs dark:border-slate-700 dark:bg-slate-950"
              />
            </label>
            <label className="flex items-end pb-1.5 text-xs">
              <input
                type="checkbox"
                checked={require40Pages}
                onChange={(e) => setRequire40Pages(e.target.checked)}
                className="mr-2 accent-indigo-600"
              />
              <span className="text-slate-700 dark:text-slate-300">
                Enforce 40-page minimum
              </span>
            </label>
          </div>

          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              const f = e.dataTransfer.files?.[0];
              if (f) handleUpload(f);
            }}
            onClick={() => !uploading && fileRef.current?.click()}
            className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/70 p-8 text-center transition hover:border-indigo-400 hover:bg-indigo-50/30 dark:border-slate-700 dark:bg-slate-950/60 dark:hover:border-indigo-600"
          >
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,application/pdf"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) handleUpload(f);
              }}
            />
            {uploading ? (
              <>
                <Loader2 className="h-8 w-8 animate-spin text-indigo-600" />
                <p className="mt-3 text-sm font-medium text-slate-800 dark:text-slate-200">
                  Extracting pages, chunking, and generating local embeddings...
                </p>
              </>
            ) : (
              <>
                <UploadCloud className="h-8 w-8 text-slate-400" />
                <p className="mt-3 text-sm font-medium text-slate-800 dark:text-slate-200">
                  Click or drag a PDF here to upload & index locally
                </p>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  Max 50 MB · Stored strictly on your laptop · Page numbers preserved
                </p>
              </>
            )}
          </div>

          {message && (
            <div
              className={`mt-4 flex items-center gap-2 rounded-lg px-3 py-2 text-xs ${
                message.type === "ok"
                  ? "bg-emerald-50 text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300"
                  : "bg-rose-50 text-rose-800 dark:bg-rose-950/40 dark:text-rose-300"
              }`}
            >
              {message.type === "ok" ? (
                <CheckCircle2 className="h-4 w-4 shrink-0" />
              ) : (
                <AlertCircle className="h-4 w-4 shrink-0" />
              )}
              {message.text}
            </div>
          )}
        </div>

        {/* Indexed documents list */}
        <div className="panel-card overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3.5 dark:border-slate-800">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Indexed Documents ({documents.length})
            </h3>
          </div>
          {documents.length === 0 ? (
            <div className="p-8 text-center text-sm text-slate-500">No documents indexed yet.</div>
          ) : (
            <div className="divide-y divide-slate-200 dark:divide-slate-800">
              {documents.map((doc) => (
                <div
                  key={doc.doc_id}
                  className="flex flex-wrap items-center justify-between gap-4 px-5 py-4"
                >
                  <div className="flex items-start gap-3 min-w-0 flex-1">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
                      <FileText className="h-5 w-5" />
                    </div>
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="truncate text-sm font-semibold text-slate-900 dark:text-white">
                          {doc.filename}
                        </span>
                        {doc.is_default && (
                          <span className="rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-medium text-indigo-700 dark:bg-indigo-900/50 dark:text-indigo-300">
                            Primary Evaluation Doc
                          </span>
                        )}
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${
                            doc.meets_40_page_requirement
                              ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300"
                              : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
                          }`}
                        >
                          {doc.page_count} pages {doc.meets_40_page_requirement ? "✓ ≥40" : ""}
                        </span>
                      </div>
                      <p className="mt-0.5 truncate text-xs text-slate-500 dark:text-slate-400">
                        {doc.title}
                      </p>
                      <div className="mt-1 flex flex-wrap gap-x-3 text-[11px] font-mono text-slate-400">
                        <span>{doc.chunk_count} chunks</span>
                        <span>{doc.file_size_mb} MB</span>
                        <span>
                          Chunk {doc.chunk_size_tokens}/{doc.chunk_overlap_tokens} tok
                        </span>
                        {doc.source_note && <span className="font-sans">{doc.source_note}</span>}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => onSelectForChat(doc.doc_id)}
                      className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-600 dark:bg-indigo-600 dark:hover:bg-indigo-500"
                    >
                      Ask AI
                    </button>
                    <a
                      href={`${API_BASE}/api/documents/${doc.doc_id}/file`}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                      title="Open PDF"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                    <button
                      onClick={() => handleReindex(doc)}
                      disabled={busyDocId === doc.doc_id}
                      className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                      title="Re-index with current chunk size/overlap"
                    >
                      <RefreshCw
                        className={`h-3.5 w-3.5 ${busyDocId === doc.doc_id ? "animate-spin" : ""}`}
                      />
                    </button>
                    <button
                      onClick={() => handleDelete(doc)}
                      disabled={busyDocId === doc.doc_id}
                      className="rounded-lg border border-slate-200 p-1.5 text-rose-600 hover:bg-rose-50 disabled:opacity-50 dark:border-slate-700 dark:text-rose-400 dark:hover:bg-rose-950/40"
                      title="Remove from index"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
