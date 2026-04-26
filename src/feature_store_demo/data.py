"""Synthetic feature_logs + pit_requests generator (notebook-fallback track).

Generates:
  - feature_logs (>= 100,000 rows): (entity_id, feature_name, value, valid_from)
  - pit_requests (10,000 rows):     (request_id, entity_id, ts, expected_features)
"""
from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
RAW = DATA_DIR / "raw"
PROCESSED = DATA_DIR / "processed"

FEATURE_NAMES = [
    "avg_purchase_30d",
    "login_streak",
    "support_tickets",
    "tier_score",
    "risk_flag",
]

FEATURE_VALUE_FNS = {
    "avg_purchase_30d": lambda rng, n: rng.gamma(2.0, 30.0, size=n),
    "login_streak":     lambda rng, n: rng.integers(0, 30, size=n).astype(float),
    "support_tickets":  lambda rng, n: rng.poisson(0.6, size=n).astype(float),
    "tier_score":       lambda rng, n: rng.beta(2.0, 5.0, size=n),
    "risk_flag":        lambda rng, n: rng.binomial(1, 0.08, size=n).astype(float),
}


def generate_feature_logs(
    n_rows: int = 100_000, n_entities: int = 5_000, seed: int = 42
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    base_ts = datetime(2025, 1, 1, tzinfo=timezone.utc)

    # round-robin feature_name assignment
    feature_names = np.tile(FEATURE_NAMES, n_rows // len(FEATURE_NAMES) + 1)[:n_rows]
    rng.shuffle(feature_names)

    entity_ids = rng.integers(0, n_entities, size=n_rows)
    ts_offsets = rng.integers(0, 60 * 60 * 24 * 60, size=n_rows)  # 60 days
    valid_from = [base_ts + timedelta(seconds=int(s)) for s in ts_offsets]

    values = np.zeros(n_rows, dtype=float)
    for fn in FEATURE_NAMES:
        mask = feature_names == fn
        values[mask] = FEATURE_VALUE_FNS[fn](rng, int(mask.sum()))

    return pd.DataFrame(
        {
            "entity_id": entity_ids,
            "feature_name": feature_names,
            "value": values,
            "valid_from": valid_from,
        }
    )


def generate_pit_requests(
    feature_logs: pd.DataFrame,
    n_requests: int = 10_000,
    seed: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed + 1)
    fl_min = feature_logs["valid_from"].min()
    fl_max = feature_logs["valid_from"].max()
    span_sec = int((fl_max - fl_min).total_seconds())
    entity_ids = rng.choice(feature_logs["entity_id"].unique(), size=n_requests)
    # Distribute ts across the span
    ts_offsets = rng.integers(0, span_sec, size=n_requests)
    ts = [fl_min + timedelta(seconds=int(s)) for s in ts_offsets]
    request_ids = [str(uuid.UUID(int=int(rng.integers(0, 2**128)))) for _ in range(n_requests)]
    expected = [FEATURE_NAMES] * n_requests
    return pd.DataFrame(
        {
            "request_id": request_ids,
            "entity_id": entity_ids,
            "ts": ts,
            "expected_features": expected,
        }
    )


def write_processed(feature_logs: pd.DataFrame, pit_requests: pd.DataFrame) -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    feature_logs.to_parquet(PROCESSED / "feature_logs.parquet", index=False)
    # parquet doesn't love list columns out of the box; serialize expected_features as JSON
    out_req = pit_requests.copy()
    out_req["expected_features"] = out_req["expected_features"].apply(json.dumps)
    out_req.to_parquet(PROCESSED / "pit_requests.parquet", index=False)


def run_pipeline(seed: int = 42, n_rows: int = 100_000, n_requests: int = 10_000) -> dict:
    """End-to-end notebook-fallback pipeline: generate -> materialize -> parity check."""
    from .features import (
        materialize_online,
        leakage_rate,
        parity_check,
        get_offline_training_set,
    )

    t0 = time.time()
    feature_logs = generate_feature_logs(n_rows=n_rows, seed=seed)
    pit_requests = generate_pit_requests(feature_logs, n_requests=n_requests, seed=seed)
    write_processed(feature_logs, pit_requests)

    online = materialize_online(feature_logs)
    # persist online snapshot as parquet for the notebooks
    snapshot = pd.DataFrame(
        [
            {"entity_id": k[0], "feature_name": k[1], "value": v[0], "valid_from": v[1]}
            for k, v in online.items()
        ]
    )
    snapshot.to_parquet(PROCESSED / "online_snapshot.parquet", index=False)

    offline_train = get_offline_training_set(pit_requests, feature_logs)
    leak = leakage_rate(offline_train, pit_requests, feature_logs)
    parity = parity_check(pit_requests, feature_logs, online, sample_size=500)

    elapsed = max(time.time() - t0, 1e-6)
    metrics = {
        "run_id": str(uuid.uuid4()),
        "seed": seed,
        "n_feature_logs":   int(len(feature_logs)),
        "n_pit_requests":   int(len(pit_requests)),
        "leakage_rate":     leak,
        "parity_rate":      parity["parity_rate"],
        "stale_count":      parity["stale_count"],
        "mean_freshness_sec": parity["mean_freshness_sec"],
        "elapsed_sec":      round(elapsed, 3),
    }
    (PROCESSED / "run_metrics.json").write_text(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    m = run_pipeline()
    print(
        f"feature_logs {m['n_feature_logs']:,}, "
        f"pit_requests {m['n_pit_requests']:,}; "
        f"leakage_rate={m['leakage_rate']:.4f}, parity_rate={m['parity_rate']:.4f}, "
        f"stale={m['stale_count']}, mean_freshness={m['mean_freshness_sec']:.0f}s"
    )
