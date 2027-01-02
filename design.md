# HarvestIQ Release 1.0 — Technical Design Document

**Version:** 1.0 (Final Release)  
**Client:** Yamuna Cold Storage and Agro Pvt. Ltd., Agra  
**Prepared by:** Data Science & Analytics Project Team, LogicVeda Technologies  
**Reference:** `YamunaCold-BRD-v1.0.pdf` (LV/DEL/BRD/2026-152)

---

## 1. Business Objective & Scope
Yamuna Cold Storage buys potato on its own account at harvest (Feb–Mar), stores it across four chambers, and sells from June to November. Release 1.0 delivers a reproducible analytics pipeline that reconciles all 12 monthly ledger files (Dec 2025 – Nov 2026), benchmarks purchase and sale prices against Agra and Farrukhabad Agmarknet mandi prices, quantifies storage loss and chamber costs, and surfaces farmer/buyer payment delays.

**Out of Scope (Release 1.0):** Farmer storage rent register, loans to farmers against stored stock, and price/arrival forecasting (deferred to Release 2.0).

---

## 2. Data Flow & Architecture
1. **Raw Ingestion (`data/raw/`):** 12 unmodified monthly CSV exports (`YCS_ledger_2025_12.csv` to `YCS_ledger_2026_11.csv`, 2,481 rows total). Raw files are never edited by hand and are excluded from Git.
2. **Validation & Accounting (`validate.py`):** Checks all 18 columns against `validation_rules.csv`. Mandatory failures halt downstream execution. Exact duplicates (49) and test/demo rows (15, with 1 overlap = 63 set aside) are logged to privacy-safe CSV reports without PII. Every month reconciles: `loaded + loaded_with_correction + set_aside == raw_rows`.
3. **Cleaning & Standardisation (`build_measures.py`):** Standardises dates, transaction types (`Purchase`/`Sale`), grades (`Gulla`/`Medium`/`Kirri`), varieties, chambers, and units (converted to quintals: 1 bag = 50 kg = 0.5 qtl; rates < 100 multiplied by 100 per BRD Rules 1 & 2). Drops `PARTY_NAME` and `MOBILE` (BRD Annexure A.4).
4. **Analytical Layer (DuckDB + SQL):** Loads `clean_transactions` and `daily_public_prices` into DuckDB and executes 8 modular SQL measure files under `sql/measures/`.

---

## 3. Business Measures Specification (BRD R12–R19)

Every measure is defined once in a dedicated SQL file under `sql/measures/` (BRD R10):

| BRD Ref | Measure Name | SQL File | Input Columns Required | Business Logic / Formula |
|---|---|---|---|---|
| **R12** | Purchase Price vs. Agra Market | `sql/measures/m_purchase_vs_market.sql` | `txn_date`, `txn_type`, `variety_std`, `grade_std`, `qty_qtl`, `amount_inr`, `daily_public_prices.{price_date, market, min_price_qtl, modal_price_qtl, max_price_qtl}` | Weighted avg purchase price (`SUM(amount_inr)/SUM(qty_qtl)`) vs. Agra benchmark: Gulla → Max, Medium → Modal, Kirri → Min (BRD Rule 3). |
| **R13** | Sale Price vs. Market Modal | `sql/measures/m_sale_vs_market.sql` | `txn_date`, `txn_type`, `market_std`, `variety_std`, `grade_std`, `qty_qtl`, `amount_inr`, `daily_public_prices.{price_date, market, modal_price_qtl}` | Weighted avg sale price per quintal vs. modal price of the market sold in (Agra / Farrukhabad). |
| **R14** | Payment Delays (Farmers & Buyers) | `sql/measures/m_payment_delays.sql` | `txn_month`, `txn_type`, `txn_date`, `pay_date`, `payment_delay_days` | Avg, min, and max days between `txn_date` and `pay_date` by month and transaction type. |
| **R15** | Monthly Volume Bought & Sold | `sql/measures/m_monthly_volume.sql` | `txn_month`, `txn_type`, `qty_qtl`, `bags_std` | Total quintals and 50 kg bags purchased and sold per month (BRD Rule 1). |
| **R16** | Monthly Closing Stock by Chamber | `sql/measures/m_monthly_stock_by_chamber.sql` | `txn_month`, `chamber_std`, `txn_type`, `qty_qtl`, `rotten_qtl` | Cumulative closing stock (`purchases - sales - written_off_qtl`) at month-end per chamber. |
| **R17** | Storage Loss (Weight & Write-offs) | `sql/measures/m_storage_loss.sql` | `txn_month`, `txn_type`, `qty_qtl`, `rotten_bags`, `rotten_qtl`, `remarks` | Rotten bags written off from remarks, sprouting flags, and standard monthly weight loss rate (1.0% Mar–Jun, 1.5% Jul–Nov per BRD Rule 4). |
| **R18** | Storage Result & Margins | `sql/measures/m_storage_result.sql` | `variety_std`, `grade_std`, `txn_type`, `qty_qtl`, `bags_std`, `rotten_qtl`, `amount_inr` | Sale value less purchase value less chamber cost (₹28/bag/month per BRD Rule 5), total and per quintal. |
| **R19** | Agra Weekly Arrivals & Prices | `sql/measures/m_agra_weekly_arrivals_prices.sql` | `daily_public_prices.{price_date, market, arrivals_tonnes, min_price_qtl, modal_price_qtl, max_price_qtl}` | Weekly total Agra arrivals beside average min, modal, and max prices (Mar–Nov, Should-Have). |

---

## 4. Privacy, Testing & Reproducibility
- **Privacy (BRD Annexure A.4):** `PARTY_NAME` and `MOBILE` are excluded from all validation reports, analytical tables, logs, and Git history. Farmers appear only by `PARTY_CODE`.
- **Automated Testing:** `tests/test_validation.py` verifies clean loads, fail-fast mandatory errors, unknown-column review flags, within/cross-file duplicates, strict PII exclusion, and overlap-safe row reconciliation.
- **CI/CD & Containerisation:** `Dockerfile` and `.github/workflows/ci.yml` guarantee a green build and test pass on any clean machine or GitHub Actions runner.
