"""Pipeline orchestration helpers + scorecard."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib

from .data import run_pipeline

ARTIFACT_DIR = Path(__file__).resolve().parents[2] / "models"
ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


def train_feature_store(seed: int = 42, n_rows: int = 100_000, n_requests: int = 10_000) -> dict:
    metrics = run_pipeline(seed=seed, n_rows=n_rows, n_requests=n_requests)
    save(metrics, "last_run_metrics.pkl")
    return metrics


def score_quality(metrics: dict) -> dict:
    gates = {
        "leakage_zero":    metrics["leakage_rate"] == 0.0,
        "parity_one":      metrics["parity_rate"] == 1.0,
        "freshness_observable": metrics["mean_freshness_sec"] > 0.0,
    }
    gates["all_pass"] = all(gates.values())
    return gates


def save(obj: Any, name: str) -> Path:
    path = ARTIFACT_DIR / name
    joblib.dump(obj, path)
    return path


def load(name: str) -> Any:
    return joblib.load(ARTIFACT_DIR / name)


def load_run_metrics_json() -> dict:
    p = Path(__file__).resolve().parents[2] / "data" / "processed" / "run_metrics.json"
    if not p.exists():
        return {}
    return json.loads(p.read_text())
