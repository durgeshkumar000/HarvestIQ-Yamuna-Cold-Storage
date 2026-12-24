# HarvestIQ — Week 2 Data Validation Pipeline

**Client:** Yamuna Cold Storage and Agro Pvt. Ltd., Agra  
**Project:** HarvestIQ Release 1.0 (LogicVeda Technologies Data Analytics Internship)  
**Scope:** Automated per-column validation, exact duplicate & test-row reporting, privacy-safe outputs, and monthly row-level reconciliation across all 12 monthly ledger files (Dec 2025 – Nov 2026).

---

## Project Structure

```text
logicveda_week2_validation/
├── data/
│   └── raw/                  # Place monthly raw CSV/Excel files here (ignored by Git)
├── reports/                  # Auto-generated privacy-safe CSV reports (ignored by Git)
├── tests/
│   └── test_validation.py    # Automated unit & end-to-end tests
├── validate.py               # Main repeatable validation pipeline
├── validation_rules.csv      # Explicit rules for all 18 verified ledger columns
├── requirements.txt          # Python dependencies
├── .gitignore                # Keeps raw client data, reports, and cache out of Git
└── README.md
```

---

## Setup & Execution

### 1. Install dependencies
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run automated tests
```bash
pytest -v
```

### 3. Run validation on monthly ledger files
Place the 12 unmodified monthly CSV files into `data/raw/`, then run:
```bash
python validate.py --input data/raw --rules validation_rules.csv --reports reports
```

---

## Generated Reports (Privacy-Safe)

All reports exclude `PARTY_NAME` and `MOBILE` (per BRD Annexure A.4):

1. `reports/validation_results.csv` — Per-file, per-column check results (`PASS`, `REVIEW`, `FAIL`), rows checked, and failure counts.
2. `reports/validation_rules_applied.csv` — Audit log of every rule applied per column.
3. `reports/duplicate_rows.csv` — Exact duplicates (within-file and cross-file) with `source_file`, `source_row`, `txn_no`, `party_code`, `reason`, and `review_status`.
4. `reports/test_rows.csv` — Flagged test/demo rows with `source_file`, `source_row`, `txn_no`, `party_code`, `reason`, and `review_status`.
5. `reports/row_reconciliation.csv` — Monthly row accounting verifying `loaded + loaded_with_correction + set_aside == raw_rows`.
6. `reports/validation_summary.csv` — High-level run summary and overall pipeline status.
