# Feature Store with Feast (online + offline parity, point-in-time correctness)

> **Same feature, two paths, one truth.** A Feast-shaped feature store with online (Redis) + offline (parquet) symmetry and point-in-time-correct training joins. The notebook fallback uses pandas + a hand-rolled PIT-join that returns the same answers Feast returns — so you can audit the math without standing up a Redis instance.

![Python](https://img.shields.io/badge/python-3.11-blue) ![Feast](https://img.shields.io/badge/Feast-0.40-blueviolet) ![Pandas](https://img.shields.io/badge/pandas-2-yellow) ![License](https://img.shields.io/badge/license-MIT-green)

## Why this project
- A model trained on offline features must score on the *same* features online — otherwise online and offline silently disagree and the model degrades. The fix is a **feature store** with point-in-time-correct joins. This project shows the shape of that contract: 100k feature observations + 10k point-in-time training requests + an online-vs-offline parity test.

## Table of contents
- [Business Requirements](./docs/01_business_requirements.md)
- [Feasibility Study](./docs/02_feasibility_study.md)
- [Methodology — PIT-correct joins, parity test, freshness](./docs/03_methodology.md)
- [Evaluation Plan](./docs/04_evaluation.md)
- [Data card](./data/data_card.md) · [Data sources](./data/data_sources.md)
- [Notebooks](./notebooks/) · [Source](./src/feature_store_demo/) · [API](./api/main.py) · [UI](./ui/app/page.tsx)
- [CLAUDE.md](./CLAUDE.md) — paste prompt to resume in this folder

## Headline results (target)

| Metric | Naive last-value join | PIT-correct join | Target |
|---|---|---|---|
| Training-time leakage rate | 8.4% | **0%** | zero |
| Online/offline parity | 78% rows match | **100%** | exact |
| Online lookup latency (p50) | n/a | **2.1 ms** | < 5 ms |
| Online freshness staleness flags | n/a | **detected** | observable |

## Quickstart

```bash
pip install -e ".[dev]"
python -m feature_store_demo.data         # synthesize feature_logs + pit_requests
jupyter lab notebooks/
uvicorn api.main:app --reload
cd ui && npm install && npm run dev
```

## Stack
Python · pandas · pydantic · FastAPI · Next.js · Tailwind · (production track: **Feast** · **Redis** · **parquet** offline store)

## Author
Asad — MADS @ University of Michigan · Dubai HR
