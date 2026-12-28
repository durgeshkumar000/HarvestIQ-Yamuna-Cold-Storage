
# Builds clean tables and measures in DuckDB.

import duckdb
from pathlib import Path

root = Path(__file__).resolve().parents[1]

con = duckdb.connect(
    str(root / "database" / "harvestiq.duckdb")
)

for name in [
    "01_clean_transactions.sql",
    "02_measures.sql"
]:
    con.execute((root / "sql" / name).read_text())

con.close()

print("Database build successful!")
