
# Solution Design Document

## Data flow

- **Input files:** Twelve monthly client ledger files containing potato purchase and sales records, along with historical Agra mandi prices from Agmarknet.

- **Cleaning steps:** Remove duplicate records, identify missing values, standardise dates, potato size categories, prices and weight units, and validate transaction records.

- **Output tables:** Cleaned purchase and sales tables, mandi price table, storage cost table and profitability analysis table.
