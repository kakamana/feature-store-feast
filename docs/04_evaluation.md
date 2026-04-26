# Evaluation Plan — Feature Store with Feast

## 1. Test scenario
- 100,000 entity-feature observations (`feature_logs`)
- 10,000 PIT training requests (`pit_requests`)
- A controlled "naive last-value" baseline that intentionally leaks

## 2. Primary scorecard

| Gate | Definition | Target |
|------|-----------|--------|
| Leakage rate | training rows where chosen value's valid_from > request.ts | 0% |
| Online/offline parity | rows where online value == offline PIT value | 100% |
| Online lookup latency p50 | time per `/online_features` call | < 5 ms |
| Mean freshness | mean(now − valid_from) for served online features | observable |
| Stale-feature flagging | freshness_sec > threshold flagged | always |

## 3. Naive baseline contrast
We explicitly run the wrong join (latest value per feature, ignoring `ts`) and report its leakage rate so the contrast is visible. Expected: ~5–10% leakage on the synthetic dataset.

## 4. Reproducibility
- `pytest tests/test_smoke.py` runs the full pipeline on 1k requests and asserts: leakage = 0, parity = 100%.

## 5. Production-track parity
- Documented (not executed): the Feast `get_historical_features()` and `get_online_features()` calls produce the same values when the same `feature_logs.parquet` is registered.
- Feast's own `feast validate` command would also pass on the registry produced by `features.py`.

## 6. Deployment readiness checklist
- [ ] All scorecard gates pass on default seed
- [ ] Leakage rate exactly 0.0
- [ ] Parity rate exactly 1.0
- [ ] Mean freshness recorded
- [ ] `mlops/model_card.md` (feature-store card) populated
- [ ] UI renders feature browser + parity dashboard + freshness indicator
