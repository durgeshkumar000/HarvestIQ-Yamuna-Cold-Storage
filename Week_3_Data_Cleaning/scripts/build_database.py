"""Build audited clean tables and measures in DuckDB from repository files."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'Cleaned_Data' / 'raw_status_audit.csv'
if not AUDIT.is_file():
    raise FileNotFoundError(f'Place raw_status_audit.csv in {AUDIT.parent}')
DB = ROOT / 'database' / 'harvestiq.duckdb'
DB.parent.mkdir(exist_ok=True)
with duckdb.connect(str(DB)) as con:
    con.execute('BEGIN TRANSACTION')
    try:
        con.execute('CREATE OR REPLACE TABLE raw_transactions AS SELECT * FROM read_csv(?, all_varchar=true, header=true)', [str(AUDIT)])
        con.execute("CREATE OR REPLACE TABLE set_aside AS SELECT * FROM raw_transactions WHERE row_status = 'set aside'")
        # Empty inputs are intentional until validated market and rate data arrive.
        con.execute('CREATE TABLE IF NOT EXISTS agra_market_daily (market_date DATE PRIMARY KEY, max_price DOUBLE, modal_price DOUBLE, min_price DOUBLE)')
        con.execute('CREATE TABLE IF NOT EXISTS confirmed_sale_rates (source_file VARCHAR, source_row_number VARCHAR, sale_rate_qtl DOUBLE, PRIMARY KEY(source_file, source_row_number))')
        for name in ('01_clean_transactions.sql', '02_measure.sql'):
            con.execute((ROOT / 'sql' / name).read_text(encoding='utf-8'))
        raw, clean, aside, measures = [con.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ('raw_transactions','clean_transactions','set_aside','transaction_measures')]
        if raw != clean + aside or clean != measures:
            raise ValueError('Row reconciliation failed')
        months = con.execute('SELECT count(DISTINCT source_file) FROM raw_transactions').fetchone()[0]
        if months != 12:
            raise ValueError(f'Expected 12 monthly sources, found {months}')
        con.execute('COMMIT')
    except Exception:
        con.execute('ROLLBACK')
        raise
    print(f'Database build successful! Raw={raw}, Clean={clean}, Set aside={aside}, Measures={measures}')
    print('Price gaps populated:', con.execute('SELECT count(price_gap) FROM transaction_measures').fetchone()[0])
