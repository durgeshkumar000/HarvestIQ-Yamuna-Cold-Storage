"""
HarvestIQ Week 3 — Build Clean Tables & Compute All BRD Measures (R12–R19)
Uses DuckDB over cleaned Parquet/CSV tables per BRD Annexure A.1.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

DATE_FMTS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%d/%m/%y", "%d-%b-%y", "%d-%b-%Y", "%Y/%m/%d")
TEST_RE = re.compile(r"\b(test|testing|demo|dummy|sample|trial|temp|fake|asdf|xxx)\b", re.IGNORECASE)


def parse_dt(s: str):
    s = str(s).strip()
    if not s:
        return pd.NaT
    for fmt in DATE_FMTS:
        try:
            return pd.to_datetime(s, format=fmt)
        except Exception:
            continue
    return pd.NaT


def build_clean_transactions(raw_dir: Path) -> pd.DataFrame:
    files = sorted(glob.glob(str(raw_dir / "*.csv")))
    if not files:
        raise FileNotFoundError(f"No monthly CSV files found in {raw_dir}")

    raw = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in files], ignore_index=True)
    data_cols = list(raw.columns)

    # Set aside exact duplicates and test/demo rows (consistent with Week 2)
    dup_mask = raw.duplicated(subset=data_cols, keep="first")
    test_mask = raw[data_cols].apply(lambda r: any(bool(TEST_RE.search(str(v))) for v in r), axis=1)
    df = raw[~(dup_mask | test_mask)].copy()

    df["txn_date"] = df["TXN_DATE"].apply(parse_dt).dt.strftime("%Y-%m-%d")
    df["pay_date"] = df["PAY_DATE"].apply(parse_dt).dt.strftime("%Y-%m-%d")
    df["txn_month"] = df["txn_date"].str.slice(0, 7)

    df["txn_type"] = df["TYPE"].str.strip().map({
        "PUR": "Purchase", "Purchase": "Purchase", "Kharid": "Purchase",
        "Bikri": "Sale", "Sale": "Sale", "Nikasi-Sale": "Sale",
    })
    df["grade_std"] = df["GRADE"].str.strip().map({
        "Gulla": "Gulla", "Big": "Gulla", "Bada": "Gulla", "Large": "Gulla",
        "Medium": "Medium", "Mid": "Medium", "Gola": "Medium",
        "Kirri": "Kirri", "Small": "Kirri", "Chhatta": "Kirri", "Seed size": "Kirri",
    }).fillna("Unknown")
    df["variety_std"] = df["VARIETY"].str.strip().map({
        "Pukhraj": "Kufri Pukhraj", "Kufri Pukhraj": "Kufri Pukhraj", "PUKHRAJ": "Kufri Pukhraj",
        "Kufri Bahar": "Kufri Bahar", "Bahar": "Kufri Bahar",
        "Chipsona": "Kufri Chipsona", "Kufri Chipsona": "Kufri Chipsona",
        "Safed": "Safed", "3797": "3797", "3797?": "3797",
    }).fillna(df["VARIETY"].str.strip())
    df["chamber_std"] = df["CHAMBER"].str.strip().map({
        "1": "Chamber 1", "2": "Chamber 2", "Ch-2": "Chamber 2",
        "3": "Chamber 3", "4": "Chamber 4", "IV": "Chamber 4", "": "Unknown",
    }).fillna("Unknown")
    df["market_std"] = df["MARKET"].str.strip().map({
        "Agra": "Agra", "AGRA": "Agra", "Agra Mandi": "Agra",
        "Farrukhabad": "Farrukhabad", "Azadpur": "Azadpur",
        "Direct": "Direct", "Gate": "Gate", "": "Gate",
    }).fillna("Other")

    qty_num = pd.to_numeric(df["QTY"], errors="coerce")
    unit_s = df["UNIT"].str.strip()
    df["qty_qtl"] = np.where(unit_s == "Bags", qty_num * 0.5,
                    np.where(unit_s == "Kg", qty_num / 100.0, qty_num))
    df["bags_std"] = df["qty_qtl"] * 2.0

    rate_num = pd.to_numeric(df["RATE"], errors="coerce")
    df["rate_per_qtl"] = np.where(rate_num < 100, rate_num * 100.0, rate_num)
    df["amount_inr"] = pd.to_numeric(df["AMOUNT"], errors="coerce")

    df["rotten_bags"] = df["REMARKS"].apply(
        lambda r: float(m.group(1)) if (m := re.search(r"rotten\s+(\d+)\s+bags?", str(r), re.I)) else 0.0
    )
    df["rotten_qtl"] = df["rotten_bags"] * 0.5
    df["payment_delay_days"] = (pd.to_datetime(df["pay_date"]) - pd.to_datetime(df["txn_date"])).dt.days

    # Strictly exclude PII (PARTY_NAME, MOBILE) per BRD Annexure A.4
    keep = [
        "TXN_NO", "txn_date", "txn_month", "txn_type", "PARTY_CODE", "VILLAGE",
        "variety_std", "grade_std", "qty_qtl", "bags_std", "rate_per_qtl",
        "amount_inr", "market_std", "pay_date", "payment_delay_days",
        "chamber_std", "rotten_bags", "rotten_qtl", "REMARKS",
    ]
    return df[keep].rename(columns={"TXN_NO": "txn_no", "PARTY_CODE": "party_code", "VILLAGE": "village", "REMARKS": "remarks"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Build HarvestIQ Week 3 measure tables in DuckDB.")
    parser.add_argument("--raw-dir", default="data/raw", help="Folder with 12 monthly ledger CSVs")
    parser.add_argument("--public-csv", default="data/public/agmarknet_prices.csv", help="Agmarknet daily prices CSV")
    parser.add_argument("--sql-dir", default="sql/measures", help="Folder with measure .sql files")
    parser.add_argument("--out-dir", default="outputs/measures", help="Folder for measure result CSVs")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    clean_txns = build_clean_transactions(Path(args.raw_dir))
    con = duckdb.connect(str(out_dir / "harvestiq.duckdb"))
    con.register("clean_txns_df", clean_txns)
    con.execute("CREATE OR REPLACE TABLE clean_transactions AS SELECT * FROM clean_txns_df")

    public_path = Path(args.public_csv)
    has_public = public_path.exists()
    if has_public:
        pub_df = pd.read_csv(public_path)
        con.register("pub_df", pub_df)
        con.execute("CREATE OR REPLACE TABLE daily_public_prices AS SELECT * FROM pub_df")
    else:
        print(f"[WARN] Public market file not found at {public_path}. Creating empty schema so ledger measures still run.")
        con.execute("""
            CREATE OR REPLACE TABLE daily_public_prices (
                price_date VARCHAR, market VARCHAR, arrivals_tonnes DOUBLE,
                min_price_qtl DOUBLE, modal_price_qtl DOUBLE, max_price_qtl DOUBLE
            )
        """)

    verification = []
    for sql_file in sorted(Path(args.sql_dir).glob("*.sql")):
        table_name = sql_file.stem
        sql_text = sql_file.read_text(encoding="utf-8")
        res_df = con.execute(sql_text).df()
        res_df.to_csv(out_dir / f"{table_name}.csv", index=False)

        empty_cols = [c for c in res_df.columns if res_df[c].isna().all()]
        verification.append({
            "measure_table": table_name,
            "sql_file": f"sql/measures/{sql_file.name}",
            "row_count": len(res_df),
            "empty_columns": ", ".join(empty_cols) if empty_cols else "NONE",
            "status": "PASS" if (len(res_df) > 0 and not empty_cols) else "NEEDS_PUBLIC_DATA",
        })
        print(f"[{verification[-1]['status']}] {table_name}: rows={len(res_df)}, empty_cols={verification[-1]['empty_columns']}")

    pd.DataFrame(verification).to_csv(out_dir / "measure_verification_report.csv", index=False)
    print(f"\nSaved verification report to {out_dir / 'measure_verification_report.csv'}")


if __name__ == "__main__":
    main()
