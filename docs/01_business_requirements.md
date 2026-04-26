# Business Requirements — Feature Store with Feast

## 1. Problem Statement
Models trained on offline features and scored on different (or stale) online features will silently regress. This project ships the discipline that prevents that: a feature store with a single source of truth, online + offline parity, point-in-time-correct training joins, and freshness telemetry — using **Feast** in production and a hand-rolled pandas PIT-join in the notebook fallback.

## 2. Stakeholders
| Role | Interest | Success criterion |
|------|----------|-------------------|
| Data Scientist | Reproducible training data | 0 leakage; PIT-join correct |
| ML Engineer | Online features that match training | Online/offline parity = 100% |
| Production model | Fresh features at inference time | Staleness flagged within 60s |
| Data Platform Lead | Auditable feature definitions | Every feature has a YAML / function signature |

## 3. Business Objectives
1. Provide **point-in-time-correct training data** at scale.
2. Guarantee **online/offline parity** — same feature definition, same value at the same `ts`.
3. Surface **freshness** — every online feature carries a `freshness_sec`.
4. Audit-ready: feature definitions stored as code; lineage from feature to upstream source.

## 4. KPIs
| KPI | Definition | Target | Baseline |
|-----|-----------|--------|----------|
| Leakage rate | training rows whose feature `valid_from` > request `ts` | 0% | 8.4% |
| Online/offline parity | rows where online value == offline PIT value at the same ts | 100% | 78% |
| Online lookup latency p50 | wall-clock for a single `/online_features` call | < 5 ms | n/a |
| Freshness staleness flags | requests where freshness_sec > threshold | observable | n/a |

## 5. Scope
**In scope:** entity-feature observations `(entity_id, feature_name, value, valid_from)`; PIT request log `(request_id, entity_id, ts, expected_features)`; FastAPI `/online_features` + `/offline_training_set`; Next.js feature browser + parity dashboard.
**Out of scope:** Feast registry deployment, Redis cluster setup, batch feature backfills.

## 6. Constraints & Assumptions
- **No Redis required** — notebook track uses an in-memory dict.
- **No Feast required** — notebook track uses a pandas-based PIT-join helper.
- All synthetic data deterministic under `seed=42`.

## 7. Risks
| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Naive last-value join leaks future data | High | High | PIT-join with strict `valid_from <= ts` predicate |
| Online value drifts from offline due to caching bugs | Medium | High | Continuous parity test in CI |
| Stale feature served during outage | Medium | Medium | `/online_features` returns `freshness_sec` per feature |
| Feature-definition drift across teams | Medium | High | Feature definitions live in code; PR review required |

## 8. Timeline
- **Week 1** — synthetic feature_logs + pit_requests; PIT-join helper
- **Week 2** — online lookup + freshness + parity test
- **Week 3** — FastAPI `/online_features` + `/offline_training_set` + Next.js cockpit
- **Week 4** — Feast YAMLs + content
