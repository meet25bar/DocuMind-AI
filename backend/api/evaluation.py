"""Evaluation dataset and experiment results API endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter

from backend.config import EVALUATION_DIR, RESULTS_DIR

router = APIRouter(prefix="/api/evaluation", tags=["Evaluation"])


def _read_json(path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/dataset")
def get_evaluation_dataset() -> dict:
    data = _read_json(EVALUATION_DIR / "evaluation_dataset.json") or []
    return {"count": len(data), "questions": data}


@router.get("/results")
def get_evaluation_results() -> dict:
    baseline = _read_json(RESULTS_DIR / "baseline_results.json")
    improved = _read_json(RESULTS_DIR / "improved_results.json")
    summary = _read_json(RESULTS_DIR / "experiment_summary.json")
    failures = _read_json(RESULTS_DIR / "worst_failures.json")
    return {
        "has_results": baseline is not None or improved is not None,
        "summary": summary,
        "baseline": baseline,
        "improved": improved,
        "worst_failures": failures,
    }
