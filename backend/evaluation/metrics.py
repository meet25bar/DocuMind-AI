"""Transparent, reproducible retrieval and answer-quality metrics."""

from __future__ import annotations

import re
import statistics
from typing import Any


def compute_retrieval_metrics(
    retrieved_pages: list[int],
    relevant_pages: list[int],
    k: int = 5,
) -> dict[str, float | None]:
    """Compute Precision@K, Recall@K, and MRR using unique PDF page numbers.

    Returns None for out-of-document questions where relevant_pages is empty.
    """
    if not relevant_pages:
        return {"precision_at_k": None, "recall_at_k": None, "mrr": None}

    rel_set = set(relevant_pages)
    # Deduplicate retrieved pages preserving rank order
    seen: list[int] = []
    for p in retrieved_pages:
        if p not in seen:
            seen.append(p)
    top_k_pages = seen[:k]

    hits = sum(1 for p in top_k_pages if p in rel_set)
    # Precision@K measures fraction of top-K retrieved slots (or unique pages) that are relevant
    denom_p = min(k, len(retrieved_pages)) if retrieved_pages else k
    chunk_hits = sum(1 for p in retrieved_pages[:k] if p in rel_set)
    precision = chunk_hits / denom_p if denom_p > 0 else 0.0
    recall = hits / len(rel_set) if rel_set else 0.0

    mrr = 0.0
    for rank, p in enumerate(retrieved_pages[:k], start=1):
        if p in rel_set:
            mrr = 1.0 / rank
            break

    return {
        "precision_at_k": round(precision, 4),
        "recall_at_k": round(recall, 4),
        "mrr": round(mrr, 4),
    }


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def score_answer(
    answer: str,
    is_refusal: bool,
    is_out_of_document: bool,
    key_facts: list[str],
    cited_pages: list[int],
    relevant_pages: list[int],
) -> tuple[str, float, str, str]:
    """Score answer correctness honestly and deterministically.

    Returns: (label, numeric_score, hallucination_status, note)
      - label: "Correct" (1.0), "Partially Correct" (0.5), or "Incorrect" (0.0)
      - hallucination_status: "None", "Hallucinated", or "Unverified"
    """
    if is_out_of_document:
        if is_refusal:
            return (
                "Correct",
                1.0,
                "None",
                "Correctly refused to answer out-of-document question without fabricating facts.",
            )
        return (
            "Incorrect",
            0.0,
            "Hallucinated",
            "Failed to refuse an out-of-document question; generated unsupported or external claims.",
        )

    # In-document question
    if is_refusal:
        return (
            "Incorrect",
            0.0,
            "None",
            "False refusal: relevant information exists in the document but was refused.",
        )

    norm_ans = _normalize(answer)
    matched = [kf for kf in key_facts if _normalize(kf) in norm_ans]
    ratio = len(matched) / len(key_facts) if key_facts else 1.0

    rel_set = set(relevant_pages)
    valid_page_hit = any(p in rel_set for p in cited_pages)

    # Check if answer cites pages not in retrieved context
    inline_cites = [int(m) for m in re.findall(r"\[page\s*(\d+)\]", norm_ans)]
    fabricated_cites = [p for p in inline_cites if p not in set(cited_pages)]

    hallucination_status = "Hallucinated" if fabricated_cites else "None"
    note_parts = [f"Matched {len(matched)}/{len(key_facts)} key facts ({ratio:.0%})."]
    if not valid_page_hit and relevant_pages:
        note_parts.append(f"Retrieved pages {cited_pages} missed target pages {relevant_pages}.")
    if fabricated_cites:
        note_parts.append(f"Cited unretrieved page(s): {fabricated_cites}.")

    if ratio >= 0.70 and not fabricated_cites:
        return "Correct", 1.0, hallucination_status, " ".join(note_parts)
    if ratio >= 0.35:
        return "Partially Correct", 0.5, hallucination_status, " ".join(note_parts)
    return "Incorrect", 0.0, hallucination_status if not valid_page_hit else "None", " ".join(note_parts)


def aggregate_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute honest summary statistics across an evaluation run."""
    n = len(records)
    if n == 0:
        return {}

    correct = sum(1 for r in records if r["correctness_label"] == "Correct")
    partial = sum(1 for r in records if r["correctness_label"] == "Partially Correct")
    incorrect = sum(1 for r in records if r["correctness_label"] == "Incorrect")
    weighted_acc = (correct + 0.5 * partial) / n
    strict_acc = correct / n

    latencies = [r["latency_ms"] for r in records]
    rams = [r["process_ram_mb"] for r in records]

    in_doc = [r for r in records if not r["is_out_of_document"]]
    ood = [r for r in records if r["is_out_of_document"]]
    hallucinations = sum(1 for r in records if r["hallucination_status"] == "Hallucinated")
    ood_hallucinations = sum(1 for r in ood if r["hallucination_status"] == "Hallucinated")

    p_vals = [r["precision_at_k"] for r in in_doc if r["precision_at_k"] is not None]
    r_vals = [r["recall_at_k"] for r in in_doc if r["recall_at_k"] is not None]
    mrr_vals = [r["mrr"] for r in in_doc if r["mrr"] is not None]

    # Breakdown by category
    by_cat: dict[str, dict[str, Any]] = {}
    for cat in ("Easy", "Hard", "Out-of-Document"):
        sub = [r for r in records if r["category"] == cat]
        if not sub:
            continue
        c = sum(1 for r in sub if r["correctness_label"] == "Correct")
        p = sum(1 for r in sub if r["correctness_label"] == "Partially Correct")
        by_cat[cat] = {
            "total": len(sub),
            "correct": c,
            "partial": p,
            "incorrect": len(sub) - c - p,
            "weighted_accuracy_pct": round(((c + 0.5 * p) / len(sub)) * 100, 1),
        }

    return {
        "total_questions": n,
        "correct": correct,
        "partially_correct": partial,
        "incorrect": incorrect,
        "strict_accuracy_pct": round(strict_acc * 100, 1),
        "weighted_accuracy_pct": round(weighted_acc * 100, 1),
        "hallucination_count": hallucinations,
        "hallucination_rate_pct": round((hallucinations / n) * 100, 1),
        "ood_total": len(ood),
        "ood_correct_refusals": len(ood) - ood_hallucinations,
        "ood_hallucination_rate_pct": round((ood_hallucinations / len(ood)) * 100, 1) if ood else 0.0,
        "latency_avg_ms": round(statistics.mean(latencies), 1),
        "latency_median_ms": round(statistics.median(latencies), 1),
        "latency_min_ms": round(min(latencies), 1),
        "latency_max_ms": round(max(latencies), 1),
        "ram_avg_mb": round(statistics.mean(rams), 1),
        "ram_peak_mb": round(max(rams), 1),
        "precision_at_k": round(statistics.mean(p_vals), 4) if p_vals else 0.0,
        "recall_at_k": round(statistics.mean(r_vals), 4) if r_vals else 0.0,
        "mrr": round(statistics.mean(mrr_vals), 4) if mrr_vals else 0.0,
        "by_category": by_cat,
    }
