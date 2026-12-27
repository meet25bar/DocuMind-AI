"use client";

import {
  MessageSquareText,
  LayoutDashboard,
  FileText,
  BarChart3,
  ShieldCheck,
  Sun,
  Moon,
  Cpu,
  Lock,
} from "lucide-react";
import type { SystemStatus } from "@/lib/types";

export type TabKey = "chat" | "dashboard" | "documents" | "evaluation" | "privacy";

interface SidebarProps {
  activeTab: TabKey;
  onSelect: (tab: TabKey) => void;
  status: SystemStatus | null;
  dark: boolean;
  onToggleTheme: () => void;
}

const NAV_ITEMS: { key: TabKey; label: string; icon: React.ElementType; desc: string }[] = [
  { key: "chat", label: "Ask AI", icon: MessageSquareText, desc: "Grounded QA & Evidence" },
  { key: "dashboard", label: "Dashboard", icon: LayoutDashboard, desc: "Model & Telemetry" },
  { key: "documents", label: "Documents", icon: FileText, desc: "Upload & Index PDFs" },
  { key: "evaluation", label: "Evaluation", icon: BarChart3, desc: "25-Q Benchmarks" },
  { key: "privacy", label: "Privacy", icon: ShieldCheck, desc: "Local Architecture" },
];

export default function Sidebar({ activeTab, onSelect, status, dark, onToggleTheme }: SidebarProps) {
  const modelReady = status?.model.status === "ready";

  return (
    <aside className="flex w-64 shrink-0 flex-col border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
      {/* Branding */}
      <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-900 text-white dark:bg-indigo-600">
            <Lock className="h-4.5 w-4.5" />
          </div>
          <div>
            <h1 className="text-sm font-semibold tracking-tight text-slate-900 dark:text-white">
              DocuMind AI
            </h1>
            <p className="text-[11px] text-slate-500 dark:text-slate-400">
              Private RAG Assistant
            </p>
          </div>
        </div>
        <button
          onClick={onToggleTheme}
          title="Toggle light/dark mode"
          className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-white transition"
        >
          {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-1 p-3">
        {NAV_ITEMS.map(({ key, label, icon: Icon, desc }) => {
          const active = activeTab === key;
          return (
            <button
              key={key}
              onClick={() => onSelect(key)}
              className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left transition ${
                active
                  ? "bg-slate-100 text-slate-900 dark:bg-slate-800/90 dark:text-white"
                  : "text-slate-600 hover:bg-slate-50 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-900 dark:hover:text-slate-100"
              }`}
            >
              <Icon
                className={`h-4 w-4 shrink-0 ${
                  active ? "text-indigo-600 dark:text-indigo-400" : "text-slate-400"
                }`}
              />
              <div className="min-w-0">
                <div className="text-sm font-medium leading-tight">{label}</div>
                <div className="truncate text-[11px] text-slate-500 dark:text-slate-400">
                  {desc}
                </div>
              </div>
            </button>
          );
        })}
      </nav>

      {/* Bottom local runtime badge */}
      <div className="border-t border-slate-200 p-3 dark:border-slate-800">
        <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-3 dark:border-emerald-900/60 dark:bg-emerald-950/30">
          <div className="flex items-center gap-2 text-xs font-medium text-emerald-800 dark:text-emerald-300">
            <span className="h-2 w-2 rounded-full bg-emerald-500" />
            100% On-Device Pipeline
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-emerald-700/90 dark:text-emerald-400/90">
            Zero cloud APIs. Documents, vectors, and inference stay strictly on this laptop.
          </p>
        </div>

        <div className="mt-2.5 flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-[11px] dark:bg-slate-900">
          <div className="flex items-center gap-1.5 min-w-0">
            <Cpu className="h-3.5 w-3.5 shrink-0 text-slate-500" />
            <span className="truncate font-mono text-slate-700 dark:text-slate-300">
              {status?.model.name ?? "qwen2.5:3b"}
            </span>
          </div>
          <span
            className={`ml-2 shrink-0 rounded px-1.5 py-0.5 text-[10px] font-medium ${
              modelReady
                ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/50 dark:text-emerald-300"
                : "bg-amber-100 text-amber-700 dark:bg-amber-900/50 dark:text-amber-300"
            }`}
          >
            {modelReady ? "Ready" : status ? "Offline" : "..."}
          </span>
        </div>
      </div>
    </aside>
  );
}
