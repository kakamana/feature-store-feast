# Data Sources — #53 Feature Store with Feast

## Primary
| # | Source | URL | Fields used | License |
|---|--------|-----|-------------|---------|
| 1 | Python feature simulator (this repo) | `src/feature_store_demo/data.py` | feature_logs + pit_requests | MIT |

## Secondary / reference
| Source | URL | Use |
|--------|-----|-----|
| Feast docs | https://docs.feast.dev/ | Production-track API; YAML shapes |
| pandas merge_asof | https://pandas.pydata.org/docs/reference/api/pandas.merge_asof.html | The PIT-join primitive |
| Tecton blog, *Feature Store Design Principles* | https://www.tecton.ai/blog/ | Conceptual reference for online/offline parity |
| MLOps community feature-store guide | https://mlops.community/ | Industry survey context |

## Synthetic fallback
The simulator is the only source. Determinism: `numpy.random.default_rng(seed)` with default seed 42.

## How to download
No download needed:
```bash
python -m feature_store_demo.data
```

## Attribution
- Feast project documentation.
- Polyzotis, Roy, Whang & Zinkevich, *Data Lifecycle Challenges in Production ML*, SIGMOD 2018.
