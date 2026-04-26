# Methodology — Feature Store with Feast

The project ships **two parallel tracks** that produce identical feature values for the same `(entity_id, feature_name, ts)` triple.

| Concept | Production track | Notebook fallback (default for this repo) |
|---------|------------------|--------------------------------------------|
| Feature registry | Feast `feature_view` definitions | Pandas function signatures + a `FEATURE_DEFINITIONS` dict |
| Offline store | Feast `FileOfflineStore` (parquet) or Snowflake | parquet under `data/processed/feature_logs.parquet` |
| Online store | Feast `RedisOnlineStore` | Python dict keyed by `(entity_id, feature_name)` |
| PIT-join | `feature_store.get_historical_features(...)` | pandas `merge_asof(direction='backward', allow_exact_matches=True)` |
| Online lookup | `feature_store.get_online_features(...)` | `online_lookup(entity_ids, feature_names)` |
| Materialization | `feast materialize` | `materialize_online()` — snapshot the latest valid values |
| Parity test | Custom CI step | `parity_check()` returns match-rate |

The notebook fallback is the runnable demo. The production track is documented but not executed in CI.

---

## 1. The point-in-time-correctness problem

A "naive last-value" join takes the latest `value` per `feature_name` per `entity_id` from the feature_log and joins it onto every training row. This **leaks future data**: a row with `ts = 2025-01-10` ends up with a feature value whose `valid_from = 2025-01-15`.

Formally, leakage at request `r` for feature $f$ is:

$$ \text{leak}(r, f) = \mathbf{1}\{\exists \text{ chosen value } v : v.\text{valid\_from} > r.\text{ts}\} $$

**PIT-correct join**: for each `(request, feature)` pair, choose the value with the largest `valid_from` such that `valid_from <= ts`. If no such value exists, return `None` (and flag as "feature not yet observed").

## 2. PIT-join in pandas

```python
def pit_join(requests, feature_logs, feature_name):
    fl = feature_logs[feature_logs['feature_name'] == feature_name]
    fl = fl.sort_values('valid_from')
    req = requests.sort_values('ts')
    out = pd.merge_asof(
        req,
        fl.rename(columns={'valid_from': 'ts', 'value': feature_name}),
        on='ts', by='entity_id',
        direction='backward', allow_exact_matches=True,
    )
    return out
```

This is the same logic Feast's `get_historical_features()` runs against the offline store.

## 3. Online store + materialization

The online store is a snapshot of the **latest valid value per (entity_id, feature_name)**. It is updated by `materialize_online()`:

```python
def materialize_online(feature_logs):
    latest = (feature_logs
              .sort_values('valid_from')
              .groupby(['entity_id', 'feature_name'], as_index=False)
              .last())
    return {(row.entity_id, row.feature_name): (row.value, row.valid_from)
            for row in latest.itertuples()}
```

`online_lookup(entity_ids, feature_names)` returns a dict + a `freshness_sec` per feature.

## 4. Online/offline parity test

For a sample of `pit_requests` whose `ts` is *now*, the online lookup must equal the PIT-join from the offline store:

$$ \text{parity\_rate} = \frac{1}{|S|} \sum_{r \in S} \mathbf{1}\{\text{online}[r] = \text{offline\_pit}[r]\} $$

Target: parity_rate = 1.0 (exact). If parity drops, either the online materialization is stale or the offline store was updated after the snapshot.

## 5. Freshness

For each online feature, freshness is:

$$ \text{freshness\_sec} = \text{now} - \text{valid\_from}_\text{latest} $$

Each `/online_features` response carries this value per feature. A configurable threshold (default 3600 sec) marks the feature as *stale*.

## 6. Feast feature_view example (production-track parity)

```python
from feast import Entity, FeatureView, Field, FileSource
from feast.types import Float32

user = Entity(name="user", join_keys=["entity_id"])

source = FileSource(
    name="feature_log",
    path="data/processed/feature_logs.parquet",
    timestamp_field="valid_from",
)

user_features_view = FeatureView(
    name="user_features",
    entities=[user],
    schema=[
        Field(name="avg_purchase_30d", dtype=Float32),
        Field(name="login_streak",     dtype=Float32),
        ...
    ],
    source=source,
)
```

The notebook track's `FEATURE_DEFINITIONS` dict maps to these field names 1:1 — no semantic drift.

## 7. Metrics contract

Every run writes `data/processed/run_metrics.json`:

```json
{
  "leakage_rate":      0.0,
  "parity_rate":       1.0,
  "mean_freshness_sec": 312.5,
  "stale_count":       4,
  "n_requests":        10000
}
```

The FastAPI endpoints expose these as part of every response.

## 8. References
- Heisey et al., *Operational ML with Feature Stores*, 2021.
- Feast docs, *Feature Views* — https://docs.feast.dev/getting-started/concepts/feature-view
- pandas docs, `merge_asof` — point-in-time joins.
- Polyzotis et al., *Data Lifecycle Challenges in Production ML*, SIGMOD 2018.
