"""FastAPI for Feature Store demo.

Endpoints:
    GET  /health
    GET  /online_features?entity_ids=1,2&feature_set=avg_purchase_30d,login_streak
            -> {features, freshness_sec}
    POST /offline_training_set                  -> {records, pit_correctness_check}
    GET  /parity                                -> {parity_rate, checked, ...}
    GET  /features                              -> feature definitions registry
    GET  /metrics                               -> last run_metrics.json
"""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Feature Store with Feast", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class OfflineRequest(BaseModel):
    request_ids: list[str] | None = Field(default=None, description="Subset of pit_requests")


class OnlineFeaturesResponse(BaseModel):
    features:       dict[str, list[float | None]]
    freshness_sec:  dict[str, float]
    stale_count:    dict[str, int]
    latency_ms:     float


class OfflineFeaturesResponse(BaseModel):
    records:               list[dict[str, Any]]
    pit_correctness_check: dict[str, float | int]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/online_features", response_model=OnlineFeaturesResponse)
def online_features(
    entity_ids: str = Query(..., description="comma-separated"),
    feature_set: str = Query(..., description="comma-separated"),
) -> OnlineFeaturesResponse:
    try:
        from src.feature_store_demo.serve import online_features as svc  # noqa: WPS433
        eids = [int(x) for x in entity_ids.split(",") if x]
        feats = [x for x in feature_set.split(",") if x]
        return OnlineFeaturesResponse(**svc(eids, feats))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/offline_training_set", response_model=OfflineFeaturesResponse)
def offline_training_set(req: OfflineRequest) -> OfflineFeaturesResponse:
    try:
        from src.feature_store_demo.serve import offline_training_set as svc  # noqa: WPS433
        return OfflineFeaturesResponse(**svc(req.request_ids))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/parity")
def parity() -> dict[str, Any]:
    try:
        from src.feature_store_demo.serve import parity_dashboard  # noqa: WPS433
        return parity_dashboard()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/features")
def features() -> dict[str, Any]:
    try:
        from src.feature_store_demo.serve import feature_definitions  # noqa: WPS433
        return feature_definitions()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/metrics")
def metrics() -> dict[str, Any]:
    try:
        from src.feature_store_demo.serve import run_metrics  # noqa: WPS433
        return run_metrics()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
