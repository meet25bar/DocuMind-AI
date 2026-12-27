"""Generate polished PDF reports and Matplotlib charts from genuine evaluation results."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def _make_charts(summary: dict) -> tuple[Path, Path]:
    bs = summary["baseline"]
    im = summary["improved"]

    # Chart 1: Accuracy, Retrieval & Hallucination comparison
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), dpi=180)
    fig.patch.set_facecolor("white")

    labels1 = ["Weighted\nAccuracy %", "Strict\nAccuracy %", "Overall\nHalluc. %", "OOD\nHalluc. %"]
    b_vals1 = [bs["weighted_accuracy_pct"], bs["strict_accuracy_pct"], bs["hallucination_rate_pct"], bs["ood_hallucination_rate_pct"]]
    i_vals1 = [im["weighted_accuracy_pct"], im["strict_accuracy_pct"], im["hallucination_rate_pct"], im["ood_hallucination_rate_pct"]]
    x1 = range(len(labels1))
    w = 0.36
    axes[0].bar([p - w / 2 for p in x1], b_vals1, w, label="Baseline (Dense FAISS)", color="#94a3b8")
    axes[0].bar([p + w / 2 for p in x1], i_vals1, w, label="Improved (Hybrid RRF)", color="#4f46e5")
    axes[0].set_xticks(list(x1))
    axes[0].set_xticklabels(labels1, fontsize=8.5)
    axes[0].set_ylim(0, 110)
    axes[0].set_title("Answer Accuracy & Hallucination Rate (%)", fontsize=10, fontweight="bold")
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=7.5, loc="upper right")
    for idx in x1:
        axes[0].text(idx - w / 2, b_vals1[idx] + 2, f"{b_vals1[idx]:.1f}", ha="center", fontsize=7)
        axes[0].text(idx + w / 2, i_vals1[idx] + 2, f"{i_vals1[idx]:.1f}", ha="center", fontsize=7)

    labels2 = ["Precision@5", "Recall@5", "MRR@5"]
    b_vals2 = [bs["precision_at_k"], bs["recall_at_k"], bs["mrr"]]
    i_vals2 = [im["precision_at_k"], im["recall_at_k"], im["mrr"]]
    x2 = range(len(labels2))
    axes[1].bar([p - w / 2 for p in x2], b_vals2, w, label="Baseline (Dense FAISS)", color="#94a3b8")
    axes[1].bar([p + w / 2 for p in x2], i_vals2, w, label="Improved (Hybrid RRF)", color="#10b981")
    axes[1].set_xticks(list(x2))
    axes[1].set_xticklabels(labels2, fontsize=9)
    axes[1].set_ylim(0, 1.12)
    axes[1].set_title("Retrieval Quality Metrics (Higher is Better)", fontsize=10, fontweight="bold")
    axes[1].grid(axis="y", alpha=0.3)
    axes[1].legend(fontsize=7.5, loc="upper right")
    for idx in x2:
        axes[1].text(idx - w / 2, b_vals2[idx] + 0.025, f"{b_vals2[idx]:.3f}", ha="center", fontsize=7)
        axes[1].text(idx + w / 2, i_vals2[idx] + 0.025, f"{i_vals2[idx]:.3f}", ha="center", fontsize=7)

    plt.tight_layout()
    c1 = REPORTS_DIR / "comparison_metrics.png"
    plt.savefig(str(c1), bbox_inches="tight")
    plt.close(fig)

    # Chart 2: Category accuracy & latency
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=180)
    cats = ["Easy", "Hard", "Out-of-Document"]
    b_cat = [bs["by_category"].get(c, {}).get("weighted_accuracy_pct", 0) for c in cats]
    i_cat = [im["by_category"].get(c, {}).get("weighted_accuracy_pct", 0) for c in cats]
    xc = range(len(cats))
    axes[0].bar([p - w / 2 for p in xc], b_cat, w, label="Baseline", color="#94a3b8")
    axes[0].bar([p + w / 2 for p in xc], i_cat, w, label="Improved", color="#4f46e5")
    axes[0].set_xticks(list(xc))
    axes[0].set_xticklabels(cats, fontsize=8.5)
    axes[0].set_ylim(0, 115)
    axes[0].set_title("Weighted Accuracy by Question Category (%)", fontsize=10, fontweight="bold")
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].legend(fontsize=7.5)
    for idx in xc:
        axes[0].text(idx - w / 2, b_cat[idx] + 2, f"{b_cat[idx]:.1f}", ha="center", fontsize=7)
        axes[0].text(idx + w / 2, i_cat[idx] + 2, f"{i_cat[idx]:.1f}", ha="center", fontsize=7)

    lat_labels = ["Average", "Median", "Max"]
    b_lat = [bs["latency_avg_ms"] / 1000, bs["latency_median_ms"] / 1000, bs["latency_max_ms"] / 1000]
    i_lat = [im["latency_avg_ms"] / 1000, im["latency_median_ms"] / 1000, im["latency_max_ms"] / 1000]
    xl = range(len(lat_labels))
    axes[1].bar([p - w / 2 for p in xl], b_lat, w, label="Baseline", color="#94a3b8")
    axes[1].bar([p + w / 2 for p in xl], i_lat, w, label="Improved", color="#0ea5e9")
    axes[1].set_xticks(list(xl))
    axes[1].set_xticklabels(lat_labels, fontsize=9)
    axes[1].set_ylabel("Seconds")
    axes[1].set_title("End-to-End Response Latency (s)", fontsize=10, fontweight="bold")
    axes[1].grid(axis="y", alpha=0.3)
    axes[1].legend(fontsize=7.5)
    for idx in xl:
        axes[1].text(idx - w / 2, b_lat[idx] + 0.1, f"{b_lat[idx]:.2f}s", ha="center", fontsize=7)
        axes[1].text(idx + w / 2, i_lat[idx] + 0.1, f"{i_lat[idx]:.2f}s", ha="center", fontsize=7)

    plt.tight_layout()
    c2 = REPORTS_DIR / "category_and_latency.png"
    plt.savefig(str(c2), bbox_inches="tight")
    plt.close(fig)
    return c1, c2


def _styles():
    styles = getSampleStyleSheet()
    title = ParagraphStyle("DocTitle", parent=styles["Title"], fontSize=18, textColor=colors.HexColor("#0f172a"), spaceAfter=10)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=12.5, textColor=colors.HexColor("#1e293b"), spaceBefore=12, spaceAfter=6)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9.2, leading=13, textColor=colors.HexColor("#334155"))
    small = ParagraphStyle("Small", parent=styles["BodyText"], fontSize=8, leading=10.5, textColor=colors.HexColor("#475569"))
    return title, h2, body, small


def _styled_table(rows, col_widths):
    t = Table(rows, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.2),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def build_all_reports() -> None:
    summary = json.loads((RESULTS_DIR / "experiment_summary.json").read_text(encoding="utf-8"))
    improved = json.loads((RESULTS_DIR / "improved_results.json").read_text(encoding="utf-8"))
    failures = json.loads((RESULTS_DIR / "worst_failures.json").read_text(encoding="utf-8"))

    c1, c2 = _make_charts(summary)
    bs, im = summary["baseline"], summary["improved"]
    cfg = summary["improved_config"]
    title, h2, body, small = _styles()

    # 1. evaluation_report.pdf
    doc = SimpleDocTemplate(str(REPORTS_DIR / "evaluation_report.pdf"), pagesize=A4, margin=1.5 * cm)
    story = [
        Paragraph("DocuMind AI — Evaluation Report", title),
        Paragraph(
            f"Primary Document: AICTE Model Curriculum for UG Degree Course in CSE (AI&amp;DS), 2021 (157 pages). "
            f"Local LLM: <b>{cfg['model']}</b> ({cfg['parameters']}, {cfg['quantization']}) via Ollama. "
            f"Embeddings: <b>all-MiniLM-L6-v2</b> (local CPU). Dataset: 25 verified questions (10 Easy, 10 Hard, 5 Out-of-Document).",
            body,
        ),
        Spacer(1, 10),
        Paragraph("Executive Summary (Improved Hybrid RRF Run)", h2),
        _styled_table([
            ["Metric", "Value", "Notes"],
            ["Weighted Accuracy", f"{im['weighted_accuracy_pct']}%", f"{im['correct']} Correct, {im['partially_correct']} Partial, {im['incorrect']} Incorrect"],
            ["Strict Accuracy", f"{im['strict_accuracy_pct']}%", "Only full-score (1.0) answers counted"],
            ["Overall Hallucination Rate", f"{im['hallucination_rate_pct']}%", f"{im['hallucination_count']}/{im['total_questions']} flagged"],
            ["OOD Correct Refusals", f"{im['ood_correct_refusals']}/{im['ood_total']}", f"OOD hallucination rate: {im['ood_hallucination_rate_pct']}%"],
            ["Precision@5 / Recall@5 / MRR", f"{im['precision_at_k']:.3f} / {im['recall_at_k']:.3f} / {im['mrr']:.3f}", "Measured on the 20 in-document questions"],
            ["Latency (Avg / Median / Min / Max)", f"{im['latency_avg_ms']/1000:.2f}s / {im['latency_median_ms']/1000:.2f}s / {im['latency_min_ms']/1000:.2f}s / {im['latency_max_ms']/1000:.2f}s", "End-to-end local retrieval + generation"],
            ["Process RAM (Avg / Peak)", f"{im['ram_avg_mb']:.0f} MB / {im['ram_peak_mb']:.0f} MB", f"Model VRAM: {im.get('model_vram_mb') or 'N/A'} MB"],
        ], [5.5 * cm, 4.5 * cm, 7.5 * cm]),
        Spacer(1, 10),
        Image(str(c1), width=17.5 * cm, height=7.0 * cm),
        Spacer(1, 8),
        Image(str(c2), width=17.5 * cm, height=6.6 * cm),
        Paragraph("25-Question Summary (Improved Run)", h2),
    ]
    q_rows = [["ID", "Category", "Score", "Halluc.", "Target → Retrieved Pages", "Latency"]]
    for r in improved["records"]:
        q_rows.append([
            r["id"],
            r["category"],
            r["correctness_label"],
            r["hallucination_status"],
            f"[{','.join(map(str, r['target_pages'])) or '-'}] → [{','.join(map(str, r['retrieved_pages']))}]",
            f"{r['latency_ms']/1000:.2f}s",
        ])
    story.append(_styled_table(q_rows, [1.2 * cm, 2.8 * cm, 2.8 * cm, 2.2 * cm, 6.2 * cm, 2.2 * cm]))
    doc.build(story)

    # 2. experiment_comparison.pdf
    doc2 = SimpleDocTemplate(str(REPORTS_DIR / "experiment_comparison.pdf"), pagesize=A4, margin=1.5 * cm)
    d = summary["delta"]
    story2 = [
        Paragraph("DocuMind AI — Before-and-After Experiment Comparison", title),
        Paragraph(
            "<b>Experimental Hypothesis:</b> Academic curriculum PDFs contain exact course codes (e.g., PC208, BS104, EEC402), "
            "textbook authors, and acronyms that dense semantic vectors alone can miss or outrank. "
            "We changed <b>ONE major variable</b>: retrieval strategy — comparing Baseline Dense FAISS "
            "against Improved Hybrid Retrieval (Dense FAISS + BM25Okapi fused with Reciprocal Rank Fusion, k=60). "
            "Model, prompt, chunk size (500 tokens), overlap (100 tokens), Top-K (5), and refusal threshold (0.28) remained identical.",
            body,
        ),
        Spacer(1, 10),
        _styled_table([
            ["Metric", "Baseline (Dense FAISS)", "Improved (Hybrid RRF)", "Delta (Imp − Base)"],
            ["Weighted Accuracy (%)", f"{bs['weighted_accuracy_pct']}%", f"{im['weighted_accuracy_pct']}%", f"{d['weighted_accuracy_pct']:+.1f}%"],
            ["Strict Accuracy (%)", f"{bs['strict_accuracy_pct']}%", f"{im['strict_accuracy_pct']}%", f"{d['strict_accuracy_pct']:+.1f}%"],
            ["Precision@5", f"{bs['precision_at_k']:.4f}", f"{im['precision_at_k']:.4f}", f"{d['precision_at_k']:+.4f}"],
            ["Recall@5", f"{bs['recall_at_k']:.4f}", f"{im['recall_at_k']:.4f}", f"{d['recall_at_k']:+.4f}"],
            ["MRR@5", f"{bs['mrr']:.4f}", f"{im['mrr']:.4f}", f"{d['mrr']:+.4f}"],
            ["Hallucination Rate (%)", f"{bs['hallucination_rate_pct']}%", f"{im['hallucination_rate_pct']}%", f"{d['hallucination_rate_pct']:+.1f}%"],
            ["OOD Refusals", f"{bs['ood_correct_refusals']}/{bs['ood_total']}", f"{im['ood_correct_refusals']}/{im['ood_total']}", "—"],
            ["Avg Latency (ms)", f"{bs['latency_avg_ms']:.1f}", f"{im['latency_avg_ms']:.1f}", f"{d['latency_avg_ms']:+.1f}"],
            ["Peak Process RAM (MB)", f"{bs['ram_peak_mb']:.1f}", f"{im['ram_peak_mb']:.1f}", f"{im['ram_peak_mb'] - bs['ram_peak_mb']:+.1f}"],
        ], [5.2 * cm, 4.2 * cm, 4.2 * cm, 3.8 * cm]),
        Spacer(1, 12),
        Image(str(c1), width=17.5 * cm, height=7.0 * cm),
        Spacer(1, 10),
        Paragraph("Trade-Off Analysis", h2),
        Paragraph(
            "Hybrid RRF adds an in-memory BM25Okapi index and lightweight rank-fusion step (only a few milliseconds of CPU overhead "
            "per query and minimal additional RAM), keeping inference speed nearly unchanged while explicitly boosting lexical precision "
            "for course codes and structured syllabus terms. Notice that multi-page synthesis questions remain challenging for a 3B "
            "parameter model when Top-5 chunks cannot cover every referenced page simultaneously.",
            body,
        ),
    ]
    doc2.build(story2)

    # 3. failure_analysis.pdf
    doc3 = SimpleDocTemplate(str(REPORTS_DIR / "failure_analysis.pdf"), pagesize=A4, margin=1.5 * cm)
    story3 = [
        Paragraph("DocuMind AI — Three Worst Failures Analysis", title),
        Paragraph(
            "The three lowest-scoring genuine failures identified objectively from the 25-question evaluation run are analyzed below.",
            body,
        ),
        Spacer(1, 8),
    ]
    for i, f in enumerate(failures, start=1):
        story3.append(Paragraph(f"Failure #{i}: [{f['id']}] {f['category']} — {f['failure_type']}", h2))
        story3.append(_styled_table([
            ["Field", "Details"],
            ["Question", Paragraph(f["question"], small)],
            ["Expected Answer", Paragraph(f["expected_answer"], small)],
            ["Actual Model Answer", Paragraph((f["actual_answer"] or "")[:700], small)],
            ["Target vs Retrieved Pages", f"Target: {f['target_pages']} | Retrieved: {f['retrieved_pages']}"],
            ["Correctness / Hallucination", f"{f['correctness_label']} | Hallucination: {f['hallucination_status']}"],
            ["Root Cause Analysis", Paragraph(f["root_cause"], small)],
            ["Proposed Solution", Paragraph(f["proposed_solution"], small)],
            ["Tested Status", f["solution_tested"]],
        ], [4.4 * cm, 13.0 * cm]))
        story3.append(Spacer(1, 10))
    doc3.build(story3)

    print("Generated PDF reports and charts in", REPORTS_DIR)


if __name__ == "__main__":
    build_all_reports()
