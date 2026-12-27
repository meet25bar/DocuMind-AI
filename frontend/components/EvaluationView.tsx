"use client";

import { useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import { AlertTriangle, CheckCircle2, Info } from "lucide-react";
import type { EvaluationResponse } from "@/lib/types";

interface EvaluationViewProps {
  data: EvaluationResponse | null;
}

export default function EvaluationView({ data }: EvaluationViewProps) {
  const [runView, setRunView] = useState<"improved" | "baseline">("improved");
  const [catFilter, setCatFilter] = useState<string>("All");

  if (!data || !data.has_results || !data.summary) {
    return (
      <div className="p-8">
        <div className="panel-card mx-auto max-w-2xl p-6 text-center">
          <Info className="mx-auto h-8 w-8 text-indigo-500" />
          <h3 className="mt-3 text-base font-semibold text-slate-900 dark:text-white">
            Evaluation results not yet generated
          </h3>
          <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
            Run <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono dark:bg-slate-800">python -m backend.evaluation.run_eval --mode both</code>{" "}
            after Ollama and <code className="font-mono">qwen2.5:3b</code> are ready to populate genuine metrics.
          </p>
        </div>
      </div>
    );
  }

  const bs = data.summary.baseline;
  const im = data.summary.improved;

  const qualityChart = [
    { metric: "Weighted Acc %", Baseline: bs.weighted_accuracy_pct, Improved: im.weighted_accuracy_pct },
    { metric: "Strict Acc %", Baseline: bs.strict_accuracy_pct, Improved: im.strict_accuracy_pct },
    { metric: "Hallucination %", Baseline: bs.hallucination_rate_pct, Improved: im.hallucination_rate_pct },
  ];

  const retrievalChart = [
    { metric: "Precision@5", Baseline: +(bs.precision_at_k * 100).toFixed(1), Improved: +(im.precision_at_k * 100).toFixed(1) },
    { metric: "Recall@5", Baseline: +(bs.recall_at_k * 100).toFixed(1), Improved: +(im.recall_at_k * 100).toFixed(1) },
    { metric: "MRR@5", Baseline: +(bs.mrr * 100).toFixed(1), Improved: +(im.mrr * 100).toFixed(1) },
  ];

  const activeRun = runView === "improved" ? data.improved : data.baseline;
  const records = (activeRun?.records || []).filter(
    (r) => catFilter === "All" || r.category === catFilter
  );

  const compRows = [
    { m: "Retrieval Strategy", b: "Dense FAISS (all-MiniLM-L6-v2)", i: "Hybrid RRF (Dense + BM25)" },
    { m: "Weighted Accuracy (%)", b: `${bs.weighted_accuracy_pct}%`, i: `${im.weighted_accuracy_pct}%` },
    { m: "Strict Accuracy (%)", b: `${bs.strict_accuracy_pct}%`, i: `${im.strict_accuracy_pct}%` },
    { m: "Correct / Partial / Incorrect", b: `${bs.correct} / ${bs.partially_correct} / ${bs.incorrect}`, i: `${im.correct} / ${im.partially_correct} / ${im.incorrect}` },
    { m: "Precision@5", b: bs.precision_at_k.toFixed(4), i: im.precision_at_k.toFixed(4) },
    { m: "Recall@5", b: bs.recall_at_k.toFixed(4), i: im.recall_at_k.toFixed(4) },
    { m: "MRR@5", b: bs.mrr.toFixed(4), i: im.mrr.toFixed(4) },
    { m: "Overall Hallucination Rate", b: `${bs.hallucination_rate_pct}%`, i: `${im.hallucination_rate_pct}%` },
    { m: "OOD Correct Refusals", b: `${bs.ood_correct_refusals}/${bs.ood_total}`, i: `${im.ood_correct_refusals}/${im.ood_total}` },
    { m: "Average Latency", b: `${(bs.latency_avg_ms / 1000).toFixed(2)}s`, i: `${(im.latency_avg_ms / 1000).toFixed(2)}s` },
    { m: "Median Latency", b: `${(bs.latency_median_ms / 1000).toFixed(2)}s`, i: `${(im.latency_median_ms / 1000).toFixed(2)}s` },
    { m: "Peak Process RAM", b: `${bs.ram_peak_mb.toFixed(0)} MB`, i: `${im.ram_peak_mb.toFixed(0)} MB` },
  ];

  return (
    <div className="subtle-scroll h-full overflow-y-auto p-6 lg:p-8">
      <div className="mx-auto max-w-6xl space-y-6">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900 dark:text-white">
            Evaluation & Before/After Experiment
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Reproducible 25-question benchmark on the 157-page official AICTE AI&amp;DS Curriculum.
            One variable changed: Dense FAISS vs Hybrid (Dense + BM25 RRF).
          </p>
        </div>

        {/* Comparison Table */}
        <div className="panel-card overflow-hidden">
          <div className="border-b border-slate-200 px-5 py-3.5 dark:border-slate-800">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Experiment Comparison Table
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 dark:bg-slate-950 dark:text-slate-400">
                <tr>
                  <th className="px-5 py-2.5 font-semibold">Metric</th>
                  <th className="px-5 py-2.5 font-semibold">Experiment 1 — Baseline</th>
                  <th className="px-5 py-2.5 font-semibold">Experiment 2 — Improved</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {compRows.map((row) => (
                  <tr key={row.m}>
                    <td className="px-5 py-2.5 font-medium text-slate-800 dark:text-slate-200">{row.m}</td>
                    <td className="px-5 py-2.5 font-mono text-slate-600 dark:text-slate-400">{row.b}</td>
                    <td className="px-5 py-2.5 font-mono font-semibold text-indigo-600 dark:text-indigo-400">{row.i}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="panel-card p-5">
            <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-white">
              Answer Accuracy &amp; Hallucination (%)
            </h3>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={qualityChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.4} />
                  <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="Baseline" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Improved" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="panel-card p-5">
            <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-white">
              Retrieval Quality Metrics (×100)
            </h3>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={retrievalChart}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.4} />
                  <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="Baseline" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Improved" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* 3 Worst Failures */}
        {data.worst_failures && data.worst_failures.length > 0 && (
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Three Worst Failures Diagnostic Analysis
            </h3>
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
              {data.worst_failures.map((f, idx) => (
                <div key={f.id} className="panel-card p-4 space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1 rounded bg-rose-50 px-2 py-0.5 text-[10px] font-semibold text-rose-700 dark:bg-rose-950/60 dark:text-rose-300">
                      <AlertTriangle className="h-3 w-3" /> Failure #{idx + 1} · {f.id}
                    </span>
                    <span className="text-[10px] font-medium text-slate-500">{f.category}</span>
                  </div>
                  <p className="text-xs font-semibold text-slate-900 dark:text-white">{f.question}</p>
                  <div className="text-[11px] text-slate-600 dark:text-slate-400">
                    <span className="font-semibold text-slate-700 dark:text-slate-300">Type:</span>{" "}
                    {f.failure_type}
                  </div>
                  <div className="text-[11px] text-slate-600 dark:text-slate-400">
                    <span className="font-semibold text-slate-700 dark:text-slate-300">Root cause:</span>{" "}
                    {f.root_cause}
                  </div>
                  <div className="text-[11px] text-slate-600 dark:text-slate-400">
                    <span className="font-semibold text-indigo-600 dark:text-indigo-400">Proposed fix:</span>{" "}
                    {f.proposed_solution}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Question-level table */}
        <div className="panel-card overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-3.5 dark:border-slate-800">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Detailed 25-Question Results
            </h3>
            <div className="flex items-center gap-2 text-xs">
              <div className="flex rounded-lg bg-slate-100 p-0.5 dark:bg-slate-800">
                <button
                  onClick={() => setRunView("improved")}
                  className={`rounded-md px-2.5 py-1 font-medium ${
                    runView === "improved"
                      ? "bg-white text-slate-900 shadow-sm dark:bg-slate-900 dark:text-white"
                      : "text-slate-500"
                  }`}
                >
                  Improved
                </button>
                <button
                  onClick={() => setRunView("baseline")}
                  className={`rounded-md px-2.5 py-1 font-medium ${
                    runView === "baseline"
                      ? "bg-white text-slate-900 shadow-sm dark:bg-slate-900 dark:text-white"
                      : "text-slate-500"
                  }`}
                >
                  Baseline
                </button>
              </div>
              <select
                value={catFilter}
                onChange={(e) => setCatFilter(e.target.value)}
                className="rounded-lg border border-slate-200 bg-white px-2 py-1 dark:border-slate-700 dark:bg-slate-900"
              >
                <option value="All">All Categories</option>
                <option value="Easy">Easy</option>
                <option value="Hard">Hard</option>
                <option value="Out-of-Document">Out-of-Document</option>
              </select>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-600 dark:bg-slate-950 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-2 font-semibold">ID</th>
                  <th className="px-4 py-2 font-semibold">Category</th>
                  <th className="px-4 py-2 font-semibold">Question</th>
                  <th className="px-4 py-2 font-semibold">Score</th>
                  <th className="px-4 py-2 font-semibold">Hallucination</th>
                  <th className="px-4 py-2 font-semibold">Target / Retrieved</th>
                  <th className="px-4 py-2 font-semibold">Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {records.map((r) => (
                  <tr key={r.id}>
                    <td className="px-4 py-2.5 font-mono font-semibold">{r.id}</td>
                    <td className="px-4 py-2.5 text-slate-500">{r.category}</td>
                    <td className="max-w-sm px-4 py-2.5 text-slate-800 dark:text-slate-200">
                      {r.question}
                    </td>
                    <td className="px-4 py-2.5">
                      <span
                        className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-semibold ${
                          r.correctness_label === "Correct"
                            ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                            : r.correctness_label === "Partially Correct"
                            ? "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300"
                            : "bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300"
                        }`}
                      >
                        {r.correctness_label === "Correct" && <CheckCircle2 className="h-3 w-3" />}
                        {r.correctness_label}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[11px]">{r.hallucination_status}</td>
                    <td className="px-4 py-2.5 font-mono text-[11px] text-slate-500">
                      [{r.target_pages.join(",") || "none"}] → [{r.retrieved_pages.join(",")}]
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[11px]">
                      {(r.latency_ms / 1000).toFixed(2)}s
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
