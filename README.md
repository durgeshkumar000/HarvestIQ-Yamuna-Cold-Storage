# HarvestIQ — Week 3 Client Measures & SQL Layer

## Quick Start
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Place the 12 monthly ledger CSVs in `data/raw/` and the Agmarknet daily prices CSV in `data/public/agmarknet_prices.csv` (columns: `price_date,market,arrivals_tonnes,min_price_qtl,modal_price_qtl,max_price_qtl`).
3. Run the one-command build:
   ```bash
   python build_measures.py
   ```
4. Check `outputs/measures/measure_verification_report.csv` for row counts and empty-column checks across all 8 measure tables.
