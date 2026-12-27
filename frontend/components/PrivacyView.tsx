"use client";

import { ShieldCheck, Lock, ServerOff, Database, HardDrive, Cpu } from "lucide-react";
import type { SystemStatus } from "@/lib/types";

interface PrivacyViewProps {
  status: SystemStatus | null;
}

export default function PrivacyView({ status }: PrivacyViewProps) {
  const guarantees = [
    {
      title: "Local LLM Inference",
      value: status?.model.name ?? "qwen2.5:3b",
      desc: "Runs inside local Ollama runtime (localhost:11434) with <4B parameters and Q4 quantization.",
      ok: status?.privacy.local_inference ?? true,
      icon: Cpu,
    },
    {
      title: "Local Embedding Generation",
      value: status?.privacy.embedding_model ?? "sentence-transformers/all-MiniLM-L6-v2",
      desc: "384-dimensional dense vectors computed on-device via PyTorch/Sentence-Transformers.",
      ok: status?.privacy.local_embeddings ?? true,
      icon: Lock,
    },
    {
      title: "Local Vector Database",
      value: status?.privacy.vector_db_engine ?? "FAISS (IndexFlatIP) + BM25Okapi",
      desc: "Persisted directly as local files (.faiss, .npy, .json). Zero external vector SaaS.",
      ok: status?.privacy.local_vector_db ?? true,
      icon: Database,
    },
    {
      title: "External LLM API Calls",
      value: "0 — Completely Disabled",
      desc: "No OpenAI, Anthropic, Gemini, or cloud inference endpoints exist in the RAG pipeline.",
      ok: !(status?.privacy.external_llm_apis_used ?? false),
      icon: ServerOff,
    },
  ];

  return (
    <div className="subtle-scroll h-full overflow-y-auto p-6 lg:p-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-5 dark:border-emerald-900/60 dark:bg-emerald-950/25">
          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-6 w-6 shrink-0 text-emerald-600 dark:text-emerald-400" />
            <div>
              <h2 className="text-lg font-semibold text-emerald-950 dark:text-emerald-200">
                Zero-Exfiltration Privacy Guarantee
              </h2>
              <p className="mt-1 text-sm text-emerald-800 dark:text-emerald-300">
                Your institution&apos;s confidential PDFs, syllabus records, policies, and research
                papers never leave this machine. DocuMind AI operates offline after initial model
                download.
              </p>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {guarantees.map(({ title, value, desc, ok, icon: Icon }) => (
            <div key={title} className="panel-card p-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Icon className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-white">{title}</h3>
                </div>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                    ok
                      ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300"
                      : "bg-rose-100 text-rose-700"
                  }`}
                >
                  {ok ? "Verified Local" : "Alert"}
                </span>
              </div>
              <div className="mt-2 font-mono text-xs text-slate-800 dark:text-slate-200">{value}</div>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
                {desc}
              </p>
            </div>
          ))}
        </div>

        <div className="panel-card p-5 space-y-3">
          <div className="flex items-center gap-2">
            <HardDrive className="h-4 w-4 text-slate-500" />
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Local Storage Boundaries
            </h3>
          </div>
          <div className="space-y-2 text-xs">
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-950">
              <div className="font-medium text-slate-600 dark:text-slate-400">Uploaded PDFs</div>
              <div className="mt-0.5 break-all font-mono text-[11px] text-slate-800 dark:text-slate-200">
                {status?.privacy.document_storage_path ?? "data/documents"}
              </div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-950">
              <div className="font-medium text-slate-600 dark:text-slate-400">FAISS Vectors &amp; Chunk Index</div>
              <div className="mt-0.5 break-all font-mono text-[11px] text-slate-800 dark:text-slate-200">
                {status?.privacy.vector_storage_path ?? "data/vector_store"}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
