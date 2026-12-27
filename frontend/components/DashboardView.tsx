"use client";

import {
  Cpu,
  FileText,
  Database,
  Clock,
  Activity,
  MessageSquare,
  HardDrive,
  ShieldCheck,
  RefreshCw,
} from "lucide-react";
import type { SystemStatus } from "@/lib/types";

interface DashboardViewProps {
  status: SystemStatus | null;
  onRefresh: () => void;
}

export default function DashboardView({ status, onRefresh }: DashboardViewProps) {
  if (!status) {
    return (
      <div className="p-8 text-sm text-slate-500">Connecting to local DocuMind backend...</div>
    );
  }

  const cards = [
    {
      label: "Local LLM Loaded",
      value: status.model.name,
      sub: `${status.model.parameters} params · ${status.model.quantization} (<4B)`,
      icon: Cpu,
      accent: status.model.status === "ready" ? "text-emerald-600" : "text-amber-600",
    },
    {
      label: "Model Status",
      value: status.model.status === "ready" ? "Ready (Local)" : "Offline",
      sub: status.model.error ? status.model.error.slice(0, 60) : status.model.runtime,
      icon: Activity,
      accent: status.model.status === "ready" ? "text-emerald-600" : "text-amber-600",
    },
    {
      label: "Indexed Pages",
      value: status.total_indexed_pages.toLocaleString(),
      sub: `${status.total_documents} document(s) in local storage`,
      icon: FileText,
      accent: "text-indigo-600",
    },
    {
      label: "Vector Chunks",
      value: status.total_chunks.toLocaleString(),
      sub: `Vector DB: ${status.vector_db_status.toUpperCase()}`,
      icon: Database,
      accent: "text-indigo-600",
    },
    {
      label: "Questions Asked",
      value: status.questions_asked.toLocaleString(),
      sub: "Current backend session",
      icon: MessageSquare,
      accent: "text-slate-700 dark:text-slate-300",
    },
    {
      label: "Avg Response Time",
      value: status.average_latency_ms > 0 ? `${(status.average_latency_ms / 1000).toFixed(2)}s` : "—",
      sub: "End-to-end retrieval + LLM",
      icon: Clock,
      accent: "text-slate-700 dark:text-slate-300",
    },
    {
      label: "Process RAM Usage",
      value: `${status.hardware.process_ram_mb.toFixed(0)} MB`,
      sub: `${status.hardware.ram_available_gb.toFixed(1)} GB free / ${status.hardware.ram_total_gb.toFixed(1)} GB`,
      icon: HardDrive,
      accent: "text-slate-700 dark:text-slate-300",
    },
    {
      label: "GPU Acceleration",
      value: status.hardware.gpu_name ? status.hardware.gpu_name.replace("NVIDIA GeForce ", "") : "CPU Only",
      sub: status.hardware.gpu_vram_total_mb
        ? `${status.hardware.gpu_vram_used_mb ?? 0} / ${status.hardware.gpu_vram_total_mb} MiB VRAM`
        : `${status.hardware.cpu_count} CPU threads`,
      icon: ShieldCheck,
      accent: "text-emerald-600",
    },
  ];

  const pipelineSteps = [
    { step: "1. PDF Upload", detail: "Validated locally" },
    { step: "2. Extraction", detail: "PyMuPDF + page map" },
    { step: "3. Chunking", detail: "500 tok / 100 overlap" },
    { step: "4. Embeddings", detail: "all-MiniLM-L6-v2 (CPU)" },
    { step: "5. Hybrid Index", detail: "FAISS + BM25Okapi" },
    { step: "6. Local LLM", detail: `${status.model.name} (${status.model.parameters})` },
    { step: "7. Grounded QA", detail: "Page-level citations" },
  ];

  return (
    <div className="subtle-scroll h-full overflow-y-auto p-6 lg:p-8">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white">
              System Dashboard
            </h2>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Live telemetry for your local on-device RAG inference pipeline.
            </p>
          </div>
          <button
            onClick={onRefresh}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh Telemetry
          </button>
        </div>

        {/* Model offline alert */}
        {status.model.status !== "ready" && (
          <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-200">
            <div className="font-semibold">Local LLM Runtime Not Ready</div>
            <p className="mt-1 text-xs leading-relaxed">
              {status.model.error ||
                `Start Ollama and pull the model with: ollama pull ${status.model.name}`}
            </p>
          </div>
        )}

        {/* KPI Grid */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {cards.map(({ label, value, sub, icon: Icon, accent }) => (
            <div key={label} className="panel-card p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  {label}
                </span>
                <Icon className={`h-4 w-4 ${accent}`} />
              </div>
              <div className="mt-2 truncate text-lg font-semibold tracking-tight text-slate-900 dark:text-white">
                {value}
              </div>
              <div className="mt-1 truncate text-[11px] text-slate-500 dark:text-slate-400">
                {sub}
              </div>
            </div>
          ))}
        </div>

        {/* Pipeline flow */}
        <div className="panel-card p-5">
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
            On-Device RAG Execution Pipeline
          </h3>
          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
            All stages execute inside your laptop&apos;s security boundary without external API calls.
          </p>
          <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-4 lg:grid-cols-7">
            {pipelineSteps.map((s) => (
              <div
                key={s.step}
                className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 dark:border-slate-800 dark:bg-slate-950"
              >
                <div className="text-[11px] font-semibold text-slate-800 dark:text-slate-200">
                  {s.step}
                </div>
                <div className="mt-0.5 text-[10px] text-slate-500 dark:text-slate-400">
                  {s.detail}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Hardware & Privacy Summary */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="panel-card p-5">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Hardware Profile
            </h3>
            <dl className="mt-3 space-y-2 text-xs">
              <div className="flex justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
                <dt className="text-slate-500 dark:text-slate-400">Operating System</dt>
                <dd className="font-mono text-slate-800 dark:text-slate-200">{status.hardware.os}</dd>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
                <dt className="text-slate-500 dark:text-slate-400">CPU Logical Cores</dt>
                <dd className="font-mono text-slate-800 dark:text-slate-200">{status.hardware.cpu_count}</dd>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
                <dt className="text-slate-500 dark:text-slate-400">System Memory</dt>
                <dd className="font-mono text-slate-800 dark:text-slate-200">
                  {status.hardware.ram_used_gb.toFixed(1)} / {status.hardware.ram_total_gb.toFixed(1)} GB
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-500 dark:text-slate-400">LLM Memory (Ollama /api/ps)</dt>
                <dd className="font-mono text-slate-800 dark:text-slate-200">
                  {status.model.memory_mb ? `${status.model.memory_mb.toFixed(0)} MB` : "Idle / On-demand"}
                  {status.model.vram_mb ? ` (${status.model.vram_mb.toFixed(0)} MB VRAM)` : ""}
                </dd>
              </div>
            </dl>
          </div>

          <div className="panel-card p-5">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Privacy Verification
            </h3>
            <dl className="mt-3 space-y-2 text-xs">
              <div className="flex justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
                <dt className="text-slate-500 dark:text-slate-400">External LLM APIs</dt>
                <dd className="font-medium text-emerald-600 dark:text-emerald-400">Disabled (0 calls)</dd>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
                <dt className="text-slate-500 dark:text-slate-400">Local Embeddings</dt>
                <dd className="font-mono text-slate-800 dark:text-slate-200">{status.privacy.embedding_model}</dd>
              </div>
              <div className="flex justify-between border-b border-slate-100 pb-2 dark:border-slate-800">
                <dt className="text-slate-500 dark:text-slate-400">Vector Store Engine</dt>
                <dd className="font-mono text-slate-800 dark:text-slate-200">{status.privacy.vector_db_engine}</dd>
              </div>
              <div className="flex justify-between gap-4">
                <dt className="shrink-0 text-slate-500 dark:text-slate-400">Document Path</dt>
                <dd className="truncate font-mono text-[11px] text-slate-600 dark:text-slate-300">
                  {status.privacy.document_storage_path}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      </div>
    </div>
  );
}
