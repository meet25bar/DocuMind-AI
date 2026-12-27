"""Reproducible evaluation runner for Experiment 1 (Baseline) & Experiment 2 (Improved)."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from backend.config import (
    DEFAULT_CHUNK_OVERLAP_TOKENS,
    DEFAULT_CHUNK_SIZE_TOKENS,
    DEFAULT_TOP_K,
    EVALUATION_DIR,
    LLM_MODEL,
    LLM_MODEL_PARAMS,
    LLM_MODEL_QUANT,
    RESULTS_DIR,
    SIMILARITY_REFUSAL_THRESHOLD,
)
from backend.evaluation.metrics import aggregate_metrics, compute_retrieval_metrics, score_answer
from backend.ingestion.service import ensure_default_document_indexed
from backend.rag.pipeline import RAGPipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
)
logger = logging.getLogger(__name__)


def _probe_gpu_mem_mb() -> int | None:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            timeout=3,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        return int(out.splitlines()[0].strip()) if out else None
    except Exception:
        return None


def run_experiment(
    name: str,
    retrieval_mode: Literal["dense", "hybrid"],
    top_k: int = DEFAULT_TOP_K,
    doc_id: str | None = None,
) -> dict[str, Any]:
    """Run all 25 evaluation questions under one fixed experimental configuration."""
    dataset_path = EVALUATION_DIR / "evaluation_dataset.json"
    questions = json.loads(dataset_path.read_text(encoding="utf-8"))

    pipeline = RAGPipeline()
    records: list[dict[str, Any]] = []
    peak_gpu_mb = _probe_gpu_mem_mb()

    logger.info("=== Starting %s (mode=%s, top_k=%d, model=%s) ===", name, retrieval_mode, top_k, LLM_MODEL)
    for idx, q in enumerate(questions, start=1):
        t0 = time.perf_counter()
        resp = pipeline.ask(
            question=q["question"],
            doc_id=doc_id,
            top_k=top_k,
            retrieval_mode=retrieval_mode,
            similarity_threshold=SIMILARITY_REFUSAL_THRESHOLD,
            record_telemetry=False,
        )
        # Retrieve raw candidate pages for retrieval metric computation even on threshold refusal
        raw_citations, raw_max_dense = pipeline.retriever.retrieve(
            query=q["question"],
            top_k=top_k,
            mode=retrieval_mode,
            doc_id=doc_id,
        )
        retrieved_pages = [c.page_number for c in raw_citations]
        ret_metrics = compute_retrieval_metrics(retrieved_pages, q["relevant_pages"], k=top_k)

        cited_pages = [c.page_number for c in resp.citations]
        label, score, hall_status, note = score_answer(
            answer=resp.answer,
            is_refusal=resp.is_refusal,
            is_out_of_document=q["is_out_of_document"],
            key_facts=q.get("key_facts", []),
            cited_pages=cited_pages,
            relevant_pages=q["relevant_pages"],
        )

        gpu_now = _probe_gpu_mem_mb()
        if gpu_now is not None:
            peak_gpu_mb = max(peak_gpu_mb or 0, gpu_now)

        passages_preview = " || ".join(
            f"[p.{c.page_number} | {c.retrieval_score:.3f}] {c.passage[:180].replace(chr(10), ' ')}"
            for c in raw_citations[:3]
        )

        rec = {
            "id": q["id"],
            "category": q["category"],
            "question": q["question"],
            "is_out_of_document": q["is_out_of_document"],
            "expected_answer": q["expected_answer"],
            "actual_answer": resp.answer,
            "target_pages": q["relevant_pages"],
            "retrieved_pages": retrieved_pages,
            "cited_pages": cited_pages,
            "retrieved_passages": passages_preview,
            "max_dense_score": round(raw_max_dense, 4),
            "is_refusal": resp.is_refusal,
            "correctness_label": label,
            "correctness_score": score,
            "hallucination_status": hall_status,
            "precision_at_k": ret_metrics["precision_at_k"],
            "recall_at_k": ret_metrics["recall_at_k"],
            "mrr": ret_metrics["mrr"],
            "latency_ms": resp.latency_ms,
            "retrieval_ms": resp.retrieval_ms,
            "generation_ms": resp.generation_ms,
            "process_ram_mb": resp.process_ram_mb,
            "gpu_mem_mb": gpu_now,
            "notes": note,
        }
        records.append(rec)
        logger.info(
            "[%2d/%2d] %s (%s) -> %s | Hall=%s | Lat=%.0fms | MaxSim=%.3f | Pages=%s (target=%s)",
            idx,
            len(questions),
            q["id"],
            q["category"],
            label,
            hall_status,
            resp.latency_ms,
            raw_max_dense,
            retrieved_pages,
            q["relevant_pages"],
        )

    summary = aggregate_metrics(records)
    model_status = pipeline.llm.get_status()
    summary["model_memory_mb"] = model_status.memory_mb
    summary["model_vram_mb"] = model_status.vram_mb
    summary["peak_gpu_mem_mb"] = peak_gpu_mb

    payload = {
        "experiment_name": name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "config": {
            "model": LLM_MODEL,
            "parameters": LLM_MODEL_PARAMS,
            "quantization": LLM_MODEL_QUANT,
            "retrieval_mode": retrieval_mode,
            "chunk_size_tokens": DEFAULT_CHUNK_SIZE_TOKENS,
            "chunk_overlap_tokens": DEFAULT_CHUNK_OVERLAP_TOKENS,
            "top_k": top_k,
            "similarity_threshold": SIMILARITY_REFUSAL_THRESHOLD,
        },
        "summary": summary,
        "records": records,
    }
    return payload


def write_csv(payload: dict[str, Any], path: Path) -> None:
    fieldnames = [
        "id",
        "category",
        "question",
        "expected_answer",
        "actual_answer",
        "target_pages",
        "retrieved_pages",
        "retrieved_passages",
        "max_dense_score",
        "correctness_label",
        "correctness_score",
        "hallucination_status",
        "precision_at_k",
        "recall_at_k",
        "mrr",
        "latency_ms",
        "retrieval_ms",
        "generation_ms",
        "process_ram_mb",
        "gpu_mem_mb",
        "notes",
    ]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in payload["records"]:
            row = {k: r.get(k) for k in fieldnames}
            row["target_pages"] = ", ".join(map(str, r["target_pages"]))
            row["retrieved_pages"] = ", ".join(map(str, r["retrieved_pages"]))
            writer.writerow(row)


def write_excel_workbook(baseline: dict[str, Any], improved: dict[str, Any], path: Path) -> None:
    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)
    sub_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
    bold_font = Font(bold=True, size=10)

    # Sheet 1: Comparison Summary
    ws = wb.active
    ws.title = "Comparison Summary"
    ws.append(["Metric", "Baseline (Dense FAISS)", "Improved (Hybrid RRF)", "Delta"])
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font

    bs, im = baseline["summary"], improved["summary"]
    rows = [
        ("Retrieval Strategy", "dense_faiss", "hybrid_rrf_dense_bm25", "1 variable changed"),
        ("Model", f"{LLM_MODEL} ({LLM_MODEL_PARAMS})", f"{LLM_MODEL} ({LLM_MODEL_PARAMS})", "Unchanged"),
        ("Chunk Size / Overlap (tokens)", f"{DEFAULT_CHUNK_SIZE_TOKENS}/{DEFAULT_CHUNK_OVERLAP_TOKENS}", f"{DEFAULT_CHUNK_SIZE_TOKENS}/{DEFAULT_CHUNK_OVERLAP_TOKENS}", "Unchanged"),
        ("Top-K", DEFAULT_TOP_K, DEFAULT_TOP_K, "Unchanged"),
        ("Weighted Accuracy (%)", bs["weighted_accuracy_pct"], im["weighted_accuracy_pct"], round(im["weighted_accuracy_pct"] - bs["weighted_accuracy_pct"], 1)),
        ("Strict Accuracy (%)", bs["strict_accuracy_pct"], im["strict_accuracy_pct"], round(im["strict_accuracy_pct"] - bs["strict_accuracy_pct"], 1)),
        ("Correct / Partial / Incorrect", f"{bs['correct']}/{bs['partially_correct']}/{bs['incorrect']}", f"{im['correct']}/{im['partially_correct']}/{im['incorrect']}", "—"),
        ("Precision@5", bs["precision_at_k"], im["precision_at_k"], round(im["precision_at_k"] - bs["precision_at_k"], 4)),
        ("Recall@5", bs["recall_at_k"], im["recall_at_k"], round(im["recall_at_k"] - bs["recall_at_k"], 4)),
        ("MRR@5", bs["mrr"], im["mrr"], round(im["mrr"] - bs["mrr"], 4)),
        ("Overall Hallucination Rate (%)", bs["hallucination_rate_pct"], im["hallucination_rate_pct"], round(im["hallucination_rate_pct"] - bs["hallucination_rate_pct"], 1)),
        ("OOD Hallucination Rate (%)", bs["ood_hallucination_rate_pct"], im["ood_hallucination_rate_pct"], round(im["ood_hallucination_rate_pct"] - bs["ood_hallucination_rate_pct"], 1)),
        ("Average Latency (ms)", bs["latency_avg_ms"], im["latency_avg_ms"], round(im["latency_avg_ms"] - bs["latency_avg_ms"], 1)),
        ("Median Latency (ms)", bs["latency_median_ms"], im["latency_median_ms"], round(im["latency_median_ms"] - bs["latency_median_ms"], 1)),
        ("Min / Max Latency (ms)", f"{bs['latency_min_ms']} / {bs['latency_max_ms']}", f"{im['latency_min_ms']} / {im['latency_max_ms']}", "—"),
        ("Average Process RAM (MB)", bs["ram_avg_mb"], im["ram_avg_mb"], round(im["ram_avg_mb"] - bs["ram_avg_mb"], 1)),
        ("Peak Process RAM (MB)", bs["ram_peak_mb"], im["ram_peak_mb"], round(im["ram_peak_mb"] - bs["ram_peak_mb"], 1)),
        ("Model VRAM (MB)", bs.get("model_vram_mb") or "N/A", im.get("model_vram_mb") or "N/A", "—"),
    ]
    for r in rows:
        ws.append(list(r))
    for col, width in [("A", 32), ("B", 26), ("C", 26), ("D", 20)]:
        ws.column_dimensions[col].width = width

    # Sheet 2 & 3: Detailed Question Results
    for sheet_name, payload in [("Baseline Results", baseline), ("Improved Results", improved)]:
        s = wb.create_sheet(sheet_name)
        headers = [
            "ID", "Category", "Question", "Expected Answer", "Actual Answer",
            "Target Pages", "Retrieved Pages", "Max Dense Sim", "Correctness",
            "Score", "Hallucination", "P@5", "R@5", "MRR", "Latency (ms)", "RAM (MB)", "Notes"
        ]
        s.append(headers)
        for cell in s[1]:
            cell.fill = header_fill
            cell.font = header_font
        for r in payload["records"]:
            s.append([
                r["id"], r["category"], r["question"], r["expected_answer"], r["actual_answer"],
                ", ".join(map(str, r["target_pages"])),
                ", ".join(map(str, r["retrieved_pages"])),
                r["max_dense_score"], r["correctness_label"], r["correctness_score"],
                r["hallucination_status"], r["precision_at_k"], r["recall_at_k"], r["mrr"],
                r["latency_ms"], r["process_ram_mb"], r["notes"]
            ])
        for row in s.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        widths = [7, 15, 34, 38, 42, 16, 16, 13, 16, 8, 14, 8, 8, 8, 13, 11, 34]
        for idx, w in enumerate(widths, start=1):
            s.column_dimensions[openpyxl.utils.get_column_letter(idx)].width = w

    wb.save(str(path))


def select_worst_failures(baseline: dict[str, Any], improved: dict[str, Any]) -> list[dict[str, Any]]:
    """Select the 3 worst genuine failures objectively from the improved run (fallback baseline)."""
    candidates = sorted(
        improved["records"],
        key=lambda r: (
            r["correctness_score"],
            0 if r["hallucination_status"] == "Hallucinated" else 1,
            r["recall_at_k"] if r["recall_at_k"] is not None else 0.0,
            -r["latency_ms"],
        ),
    )
    failures: list[dict[str, Any]] = []
    for r in candidates[:3]:
        target_set = set(r["target_pages"])
        ret_set = set(r["retrieved_pages"])
        if r["is_out_of_document"]:
            failure_type = "Hallucination / Grounding Gate Failure"
            cause = "Semantic similarity exceeded threshold or the <4B model ignored refusal instructions."
            proposal = "Raise similarity refusal threshold, tighten few-shot refusal examples, or add post-generation verification."
        elif not r["target_pages"] or len(target_set & ret_set) == 0:
            failure_type = "Retrieval Failure"
            cause = "None of the gold target pages appeared in the top-5 retrieved chunks."
            proposal = "Add metadata-aware hierarchical chunking, query expansion, or cross-encoder reranking over top-20 candidates."
        elif len(target_set & ret_set) < min(len(target_set), 3):
            failure_type = "Retrieval + Synthesis (Partial Coverage)"
            cause = (
                f"Only {len(target_set & ret_set)}/{len(target_set)} target pages were retrieved in top-5 "
                f"(retrieved {r['retrieved_pages']} vs target {r['target_pages']}), limiting multi-page synthesis."
            )
            proposal = "Increase candidate pool with reranking or multi-query decomposition for cross-semester synthesis questions."
        else:
            failure_type = "Generation / Synthesis Failure"
            cause = "Relevant pages were retrieved, but the 3B model omitted key facts or compressed the answer."
            proposal = "Use structured bullet extraction prompt, increase max_tokens, or apply a lightweight cross-encoder + prompt template."

        failures.append({
            "id": r["id"],
            "category": r["category"],
            "question": r["question"],
            "expected_answer": r["expected_answer"],
            "actual_answer": r["actual_answer"],
            "target_pages": r["target_pages"],
            "retrieved_pages": r["retrieved_pages"],
            "correctness_label": r["correctness_label"],
            "correctness_score": r["correctness_score"],
            "hallucination_status": r["hallucination_status"],
            "failure_type": failure_type,
            "root_cause": cause,
            "proposed_solution": proposal,
            "solution_tested": "Proposed for Experiment 3 (not yet tested in this run)",
            "notes": r["notes"],
        })
    return failures


def main() -> None:
    parser = argparse.ArgumentParser(description="Run DocuMind AI reproducible evaluation.")
    parser.add_argument("--mode", choices=["baseline", "improved", "both"], default="both")
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K)
    args = parser.parse_args()

    doc = ensure_default_document_indexed()
    if not doc:
        logger.error("Default AICTE PDF missing. Cannot run evaluation.")
        sys.exit(1)
    doc_id = doc["doc_id"]

    baseline_path = RESULTS_DIR / "baseline_results.json"
    improved_path = RESULTS_DIR / "improved_results.json"

    if args.mode in ("baseline", "both"):
        baseline = run_experiment("Experiment 1 — Baseline (Dense FAISS)", "dense", top_k=args.top_k, doc_id=doc_id)
        baseline_path.write_text(json.dumps(baseline, indent=2, ensure_ascii=False), encoding="utf-8")
        write_csv(baseline, RESULTS_DIR / "baseline_results.csv")
        logger.info("Baseline Summary: %s", json.dumps(baseline["summary"], indent=2))
    else:
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))

    if args.mode in ("improved", "both"):
        improved = run_experiment("Experiment 2 — Improved (Hybrid Dense + BM25 RRF)", "hybrid", top_k=args.top_k, doc_id=doc_id)
        improved_path.write_text(json.dumps(improved, indent=2, ensure_ascii=False), encoding="utf-8")
        write_csv(improved, RESULTS_DIR / "improved_results.csv")
        logger.info("Improved Summary: %s", json.dumps(improved["summary"], indent=2))
    else:
        improved = json.loads(improved_path.read_text(encoding="utf-8")) if improved_path.exists() else None

    if baseline and improved:
        write_excel_workbook(baseline, improved, RESULTS_DIR / "evaluation_results.xlsx")
        failures = select_worst_failures(baseline, improved)
        (RESULTS_DIR / "worst_failures.json").write_text(json.dumps(failures, indent=2, ensure_ascii=False), encoding="utf-8")
        summary_out = {
            "baseline": baseline["summary"],
            "improved": improved["summary"],
            "baseline_config": baseline["config"],
            "improved_config": improved["config"],
            "delta": {
                "weighted_accuracy_pct": round(improved["summary"]["weighted_accuracy_pct"] - baseline["summary"]["weighted_accuracy_pct"], 1),
                "strict_accuracy_pct": round(improved["summary"]["strict_accuracy_pct"] - baseline["summary"]["strict_accuracy_pct"], 1),
                "precision_at_k": round(improved["summary"]["precision_at_k"] - baseline["summary"]["precision_at_k"], 4),
                "recall_at_k": round(improved["summary"]["recall_at_k"] - baseline["summary"]["recall_at_k"], 4),
                "mrr": round(improved["summary"]["mrr"] - baseline["summary"]["mrr"], 4),
                "latency_avg_ms": round(improved["summary"]["latency_avg_ms"] - baseline["summary"]["latency_avg_ms"], 1),
                "hallucination_rate_pct": round(improved["summary"]["hallucination_rate_pct"] - baseline["summary"]["hallucination_rate_pct"], 1),
            },
        }
        (RESULTS_DIR / "experiment_summary.json").write_text(json.dumps(summary_out, indent=2), encoding="utf-8")
        logger.info("Saved evaluation_results.xlsx, experiment_summary.json, and worst_failures.json")


if __name__ == "__main__":
    main()
