# HarvestIQ — Yamuna Cold Storage Analytics (Release v1.0.0)

Automated data validation, DuckDB analytical SQL measures, and reproducible release pipeline for **Yamuna Cold Storage and Agro Pvt. Ltd., Agra** (LogicVeda Technologies).

## Key Documents
- **[Release Note (`release_note.md`)](release_note.md)** — Summary of v1.0.0 deliverables, run instructions, and known limits.
- **[Design Document (`design.md`)](design.md)** — Full architecture, data flow, privacy controls, and BRD measure definitions (R12–R19) mapped to their SQL files.

## Quick Start (Local)
```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

To run against the 12 monthly ledger files (placed in `data/raw/`) and Agmarknet daily prices (`data/public/agmarknet_prices.csv`):
```bash
python validate.py --input data/raw --rules validation_rules.csv --reports reports
python build_measures.py --raw-dir data/raw --public-csv data/public/agmarknet_prices.csv
```

## Docker Rebuild (Clean Machine)
```bash
docker build -t harvestiq:v1.0.0 .
docker run --rm harvestiq:v1.0.0
```

## CI / GitHub Actions
Every push, pull request, and `v*` tag automatically runs `.github/workflows/ci.yml`, which:
1. Installs Python 3.11 and all dependencies from `requirements.txt`.
2. Runs the full automated test suite (`python -m unittest discover -s tests -v`).
3. Builds and runs the Docker container to verify a clean-machine rebuild.
