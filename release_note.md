# HarvestIQ Release v1.0.0

**Release Date:** 12 January 2027  
**Client:** Yamuna Cold Storage and Agro Pvt. Ltd., Agra  
**Project Code:** HarvestIQ, Release 1.0 (LogicVeda Technologies)

## What Is Included
- **Automated Data Validation (`validate.py`, `validation_rules.csv`):** Per-column validation for all 18 verified ledger columns, fail-fast enforcement on mandatory checks, privacy-safe duplicate/test-row reporting (zero PII exposed), and monthly row reconciliation across all 12 monthly files (2,481 raw rows).
- **Clean Analytical Tables & BRD Measures (`build_measures.py`, `sql/measures/*.sql`):** DuckDB-backed clean transaction pipeline and 8 documented SQL measures covering BRD R12–R19 (purchase/sale prices vs. Agra & Farrukhabad mandi benchmarks, farmer/buyer payment delays, monthly volume, chamber closing stock, storage loss, storage result/margins, and weekly Agra arrivals).
- **Reproducible Packaging & CI (`Dockerfile`, `.github/workflows/ci.yml`, `tests/test_validation.py`):** Automated unit/end-to-end test suite, Docker container build, and GitHub Actions CI pipeline.
- **Documentation (`design.md`, `README.md`):** Complete Release 1.0 architecture, measure definitions, and setup guide.

## How to Run It
1. **Local (Python 3.11+):**
   ```bash
   pip install -r requirements.txt
   python -m unittest discover -s tests -v
   # Place the 12 monthly CSVs in data/raw/ and Agmarknet CSV in data/public/agmarknet_prices.csv
   python validate.py --input data/raw --rules validation_rules.csv --reports reports
   python build_measures.py --raw-dir data/raw --public-csv data/public/agmarknet_prices.csv
   ```
2. **Docker (Clean Machine Rebuild):**
   ```bash
   docker build -t harvestiq:v1.0.0 .
   docker run --rm harvestiq:v1.0.0
   ```

## Known Limits
- **Confidential Raw Data Excluded:** Per BRD Annexure A.4, raw client ledgers containing farmer names and mobile numbers are excluded from Git and Docker images; users must mount or place raw files in `data/raw/` locally to run full ledger processing.
- **Public Market Data Dependency:** Measures R12, R13, and R19 require the downloaded Agmarknet daily prices CSV (`data/public/agmarknet_prices.csv`); missing market days are reported as gaps rather than silently filled.
- **Forecasting Out of Scope:** Price and arrival forecasting (ML models) are deferred to Release 2.0 per BRD Section 5.2.
- **Open Client Decisions:** Final treatment of `"3797?"` variety labels, `"Chamber IV"` mapping, and store-manager vs. standard weight-loss counts follow documented defaults pending final client sign-off.
