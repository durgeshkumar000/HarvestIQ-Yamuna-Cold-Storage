import hashlib
from pathlib import Path
import duckdb
import pandas as pd

RAW_DIR = Path("data/raw")
DB_PATH = Path("data/harvestiq.duckdb")
LOG_PATH = Path("load_log.csv")


def get_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    files = sorted(
        [p for p in RAW_DIR.iterdir() if p.suffix.lower() in [".csv", ".xlsx", ".xls"]]
    )
    if not files:
        print("data/raw folder mein koi CSV ya Excel file nahi mili!")
        return

    con = duckdb.connect(str(DB_PATH))
    log_rows = []
    all_dfs = []

    for f in files:
        checksum_before = get_sha256(f)

        if f.suffix.lower() == ".csv":
            df = pd.read_csv(f)
        else:
            df = pd.read_excel(f)

        file_row_count = len(df)
        set_aside_rows = 0
        loaded_rows = len(df) - set_aside_rows

        df["_source_file"] = f.name
        all_dfs.append(df)

        checksum_after = get_sha256(f)

        log_rows.append(
            {
                "file_name": f.name,
                "file_row_count": file_row_count,
                "loaded_rows": loaded_rows,
                "set_aside_rows": set_aside_rows,
                "difference": file_row_count - (loaded_rows + set_aside_rows),
                "checksum_before": checksum_before,
                "checksum_after": checksum_after,
                "checksum_match": checksum_before == checksum_after,
            }
        )

    combined = pd.concat(all_dfs, ignore_index=True)
    con.register("combined_df", combined)
    con.execute("CREATE OR REPLACE TABLE raw_transactions AS SELECT * FROM combined_df")
    con.close()

    log_df = pd.DataFrame(log_rows)
    log_df.to_csv(LOG_PATH, index=False)
    print(f"Done! {len(files)} files loaded. Log saved to {LOG_PATH}")
    print(log_df[["file_name", "file_row_count", "loaded_rows", "difference", "checksum_match"]])


if __name__ == "__main__":
    main()