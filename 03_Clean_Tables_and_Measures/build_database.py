import duckdb
from pathlib import Path

root = Path(__file__).resolve().parent.parent

con = duckdb.connect(str(root / "database" / "harvestiq.duckdb"))

for sql_file in [
    "01_clean_transactions.sql",
    "02_measure.sql"
]:
    con.execute((root / "sql" / sql_file).read_text(encoding="utf-8"))

con.close()
print("Database build successful!")
