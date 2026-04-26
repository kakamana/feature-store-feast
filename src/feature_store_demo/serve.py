"""Serve helpers used by the FastAPI."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import pandas as pd

from . import features as features_mod
from . import models as models_mod

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
PROCESSED = DATA_DIR / "processed"


@lru_cache(maxsize=1)
def _load_state() -> dict:
    """Load feature_logs + materialized online store from disk."""
    fl_path = PROCESSED / "feature_logs.parquet"
    if not fl_path.exists():
        return {"feature_logs": None, "online": None, "loaded_at": None}
    feature_logs = pd.read_parquet(fl_path)
    online = features_mod.materialize_online(feature_logs)
    return {
        "feature_logs": feature_logs,
        "online": online,
        "loaded_at": datetime.now(timezone.utc).isoformat(),
    }


def online_features(entity_ids: list[int], feature_set: list[str]) -> dict:
    state = _load_state()
    if state["online"] is None:
        raise RuntimeError("feature store not initialized; run `python -m feature_store_demo.data`")
    t0 = time.time()
    result = features_mod.online_lookup(state["online"], entity_ids, feature_set)
    latency_ms = (time.time() - t0) * 1000
    return {
        "features":       result["features"],
        "freshness_sec":  result["freshness_sec"],
        "stale_count":    result["stale_count_per_feature"],
        "latency_ms":     round(latency_ms, 3),
    }


def offline_training_set(request_ids: list[str] | None = None) -> dict:
    state = _load_state()
    if state["feature_logs"] is None:
        raise RuntimeError("feature store not initialized; run `python -m feature_store_demo.data`")
    pit_path = PROCESSED / "pit_requests.parquet"
    pit = pd.read_parquet(pit_path)
    pit["expected_features"] = pit["expected_features"].apply(json.loads)
    if request_ids:
        pit = pit[pit["request_id"].isin(request_ids)]
    if pit.empty:
        return {"records": [], "pit_correctness_check": {"leakage_rate": 0.0, "rows": 0}}
    train = features_mod.get_offline_training_set(pit, state["feature_logs"])
    leak = features_mod.leakage_rate(train, pit, state["feature_logs"])
    records = train.head(50).to_dict(orient="records")
    # ts -> isoformat for JSON friendliness
    for r in records:
        if hasattr(r.get("ts", None), "isoformat"):
            r["ts"] = r["ts"].isoformat()
    return {
        "records": records,
        "pit_correctness_check": {
            "leakage_rate": leak,
            "rows":         int(len(train)),
        },
    }


def parity_dashboard() -> dict:
    state = _load_state()
    if state["feature_logs"] is None:
        return {"parity_rate": None, "checked": 0}
    pit = pd.read_parquet(PROCESSED / "pit_requests.parquet")
    return features_mod.parity_check(pit, state["feature_logs"], state["online"], sample_size=500)


def run_metrics() -> dict:
    return models_mod.load_run_metrics_json()


def feature_definitions() -> dict:
    return features_mod.FEATURE_DEFINITIONS
