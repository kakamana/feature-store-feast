# Feature-Store Card — Feature Store with Feast

> This is a **feature-store card**, not a model card. The artifact is a Feast-shaped feature store (production) plus a pandas PIT-join helper (notebook fallback).

## Intended use
Reference implementation of online + offline feature parity, point-in-time-correct training joins, and freshness telemetry. Use as a teaching artifact, a starter template, or a sanity benchmark for production feature stores.

## Inputs
- 100,000 entity-feature observations `(entity_id, feature_name, value, valid_from)`
- 10,000 PIT training requests `(request_id, entity_id, ts, expected_features)`

## Outputs
- `feature_logs.parquet`, `pit_requests.parquet`, `online_snapshot.parquet`
- `run_metrics.json` — leakage_rate, parity_rate, mean_freshness_sec, stale_count

## Quality gates
| Gate | Target |
|------|--------|
| Leakage rate | 0% |
| Online/offline parity | 100% |
| Mean freshness | observable per request |
| Stale flag | emitted whenever feature age > threshold |

## Limitations
- Feature definitions are mirrored, not auto-derived from a Feast registry (production track is documented but not deployed in CI).
- Online store is in-process; production uses Redis with TTL + key-eviction.

## Ethical considerations
- Synthetic data only.
- Feature definitions are explicit and auditable.

## Ownership
- On-call: Asad
- Runbook: `mlops/runbook.md` (TBD)
