# Feasibility Study — Feature Store with Feast

## 1. Data feasibility
- **Source:** Python feature simulator (`src/feature_store_demo/data.py`).
- **`feature_logs`** (≥ 100,000 rows): `(entity_id, feature_name, value, valid_from)` — one row per (entity, feature) update event.
- **`pit_requests`** (10,000 rows): `(request_id, entity_id, ts, expected_features)` — synthetic training-row requests with the ground-truth expected feature set.
- **Why simulated:** the leakage and parity gates need ground truth, and ground truth is easiest to fabricate. Production swap-in: any source emitting (entity, feature, value, valid_from) — Postgres CDC, Kafka, dbt seed.

## 2. Technical feasibility
- **Notebook track (default):**
  - **Offline store**: parquet of `feature_logs`.
  - **Online store**: Python dict keyed by `(entity_id, feature_name)` → latest `(value, valid_from)`.
  - **PIT-join**: pandas merge_asof with `direction="backward"` and `allow_exact_matches=True`, partitioned by `feature_name`.
  - **Parity test**: for a sample of `pit_requests`, compare the online dict's value at `ts` against the offline PIT-join result.
- **Production track:**
  - **Feast** with a `RedisOnlineStore` and a `FileOfflineStore` (parquet) or Snowflake.
  - `feature_view`s defined in `features.py` mirror the pandas function signatures.
  - **Redis** for online; **parquet** or warehouse for offline.
- **Compute**: notebook track runs in <10 seconds on a laptop CPU.

## 3. Economic feasibility
| Line item | Notebook track | Production track |
|-----------|----------------|------------------|
| Compute | $0 | ~$30/mo (small Redis) |
| Offline store | $0 (parquet) | ~$5/mo (S3 parquet) or warehouse |
| Feast registry | $0 | $0 (file-based) or ~$10 (DynamoDB) |
| **Total** | **~$0 / mo** | **~$45 / mo** |

## 4. Operational feasibility
- **Reruns**: deterministic with fixed seed → CI asserts leakage = 0 and parity = 100%.
- **Monitoring**: `data/processed/run_metrics.json` — leakage_rate, parity_rate, mean_freshness_sec.
- **Alerting**: parity < 100% blocks deploy.

## 5. Ethical / legal feasibility
- All data synthetic; no PII.
- Entity-level features are explicitly named so downstream users know what they're consuming.

## 6. Recommendation
**Go.** Two-track design: pandas notebook proves the math; Feast YAML files in `src/feature_store_demo/features.py` document the production form for swap-in.
