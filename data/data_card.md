# Data Card — #53 Feature Store with Feast

## Dataset composition

| Layer | Source | Rows × cols | Purpose |
|-------|--------|-------------|---------|
| feature_logs | Python simulator | 100,000 × 4 | Entity-feature observations through time |
| pit_requests | Python simulator | 10,000 × 4 | Point-in-time training-row requests with expected feature names |

## feature_logs schema

| column | type | nullable | notes |
|--------|------|----------|-------|
| `entity_id` | int [0, 5_000) | no | synthetic |
| `feature_name` | enum | no | one of 5 features (see below) |
| `value` | float | no | numeric feature value |
| `valid_from` | datetime UTC | no | when this value became valid |

## pit_requests schema

| column | type | nullable | notes |
|--------|------|----------|-------|
| `request_id` | string (uuid4) | no | unique |
| `entity_id` | int | no | matches feature_logs.entity_id |
| `ts` | datetime UTC | no | the as-of time for the join |
| `expected_features` | list[string] | no | the feature_names that should be retrieved |

## Features used in the simulator
- `avg_purchase_30d` — rolling mean purchase amount
- `login_streak`     — consecutive days logged in
- `support_tickets`  — count over last 90d
- `tier_score`       — 0..1 loyalty score
- `risk_flag`        — 0/1 flag

## PII
None. `entity_id` is integer in `[0, 5_000)`.

## Splits
N/A — this is feature-store correctness data, not a model dataset.

## Reproducing
```bash
python -m feature_store_demo.data
```
Outputs:
- `data/processed/feature_logs.parquet`
- `data/processed/pit_requests.parquet`
- `data/processed/online_snapshot.parquet` (materialized online store)
- `data/processed/run_metrics.json`

## Licensing
- Synthetic data — MIT (this repo).
