"""
Yamuna Cold Storage (HarvestIQ) — Week 2 Data Validation Pipeline
LogicVeda Technologies Data Analytics Internship

Validates every column on every load, halts downstream processing on mandatory
failures, lists exact duplicates and suspicious test/demo rows in privacy-safe
reports (zero PII exposed), and reconciles every raw row per file.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd

SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".parquet"}
DATE_FORMATS = (
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%d/%m/%y",
    "%d-%b-%y",
    "%d-%b-%Y",
    "%Y/%m/%d",
)
TEST_KEYWORD_RE = re.compile(
    r"\b(test|testing|demo|dummy|sample|trial|temp|fake|asdf|xxx)\b",
    re.IGNORECASE,
)
PLACEHOLDER_MOBILES = {"0000000000", "9999999999", "1234567890", "1111111111"}


def parse_bool(value: Any) -> bool:
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def parse_date_value(raw: str) -> pd.Timestamp | None:
    text = str(raw).strip()
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return pd.to_datetime(text, format=fmt)
        except Exception:
            continue
    return None


def load_rules(rules_path: str | Path) -> dict[str, dict[str, Any]]:
    rules_df = pd.read_csv(rules_path, dtype=str, keep_default_na=False)
    rules: dict[str, dict[str, Any]] = {}
    for _, row in rules_df.iterrows():
        col = str(row["column_name"]).strip()
        if not col:
            continue
        allowed_raw = str(row.get("allowed_values", "")).strip()
        allowed = [v.strip() for v in allowed_raw.split("|") if v.strip()] if allowed_raw else []
        rules[col] = {
            "column_name": col,
            "rule": str(row.get("rule", "not_blank")).strip().lower(),
            "required": parse_bool(row.get("required", "false")),
            "severity": str(row.get("severity", "review")).strip().lower() or "review",
            "allowed_values": allowed,
            "min_value": float(row["min_value"]) if str(row.get("min_value", "")).strip() else None,
            "max_value": float(row["max_value"]) if str(row.get("max_value", "")).strip() else None,
            "min_date": pd.to_datetime(row["min_date"]) if str(row.get("min_date", "")).strip() else None,
            "max_date": pd.to_datetime(row["max_date"]) if str(row.get("max_date", "")).strip() else None,
            "pii": parse_bool(row.get("pii", "false")),
            "notes": str(row.get("notes", "")).strip(),
            "source": "configured",
        }
    return rules


def load_source_file(file_path: Path) -> pd.DataFrame:
    ext = file_path.suffix.lower()
    if ext == ".csv":
        df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    elif ext in {".xlsx", ".xls"}:
        df = pd.read_excel(file_path, dtype=str, keep_default_na=False)
    elif ext == ".parquet":
        df = pd.read_parquet(file_path).fillna("").astype(str)
    else:
        raise ValueError(f"Unsupported file format: {ext}")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def discover_input_files(input_path: str | Path) -> list[Path]:
    p = Path(input_path)
    if p.is_file():
        return [p]
    if p.is_dir():
        files = [
            f for f in sorted(p.iterdir())
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
        ]
        return files
    matched = [Path(m) for m in sorted(glob.glob(str(input_path)))]
    return [f for f in matched if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS]


def validate_column(series: pd.Series, rule_cfg: dict[str, Any]) -> tuple[pd.Series, str]:
    """
    Returns (failed_mask, detail_note).
    failed_mask is a boolean Series aligned with `series` where True = row failed rule.
    """
    cleaned = series.astype(str).str.strip()
    is_blank = cleaned == ""
    rule = rule_cfg["rule"]
    required = rule_cfg["required"]

    failed = pd.Series(False, index=series.index)
    reasons = []

    if required:
        failed |= is_blank
        if is_blank.any():
            reasons.append(f"{int(is_blank.sum())} blank(s)")

    non_blank_idx = cleaned[~is_blank].index
    non_blank_vals = cleaned.loc[non_blank_idx]

    if rule == "not_blank":
        pass
    elif rule in {"numeric", "positive", "non_negative"}:
        nums = pd.to_numeric(non_blank_vals, errors="coerce")
        bad_num = nums.isna()
        if bad_num.any():
            failed.loc[non_blank_idx[bad_num]] = True
            reasons.append(f"{int(bad_num.sum())} non-numeric")
        valid_nums = nums[~bad_num]
        if rule == "positive":
            bad_pos = valid_nums <= 0
            if bad_pos.any():
                failed.loc[valid_nums.index[bad_pos]] = True
                reasons.append(f"{int(bad_pos.sum())} non-positive")
        elif rule == "non_negative":
            bad_neg = valid_nums < 0
            if bad_neg.any():
                failed.loc[valid_nums.index[bad_neg]] = True
                reasons.append(f"{int(bad_neg.sum())} negative")
        if rule_cfg.get("min_value") is not None:
            below = valid_nums < rule_cfg["min_value"]
            if below.any():
                failed.loc[valid_nums.index[below]] = True
                reasons.append(f"{int(below.sum())} below min_value")
        if rule_cfg.get("max_value") is not None:
            above = valid_nums > rule_cfg["max_value"]
            if above.any():
                failed.loc[valid_nums.index[above]] = True
                reasons.append(f"{int(above.sum())} above max_value")
    elif rule == "date":
        parsed = non_blank_vals.apply(parse_date_value)
        bad_dt = parsed.isna()
        if bad_dt.any():
            failed.loc[non_blank_idx[bad_dt]] = True
            reasons.append(f"{int(bad_dt.sum())} invalid date(s)")
        valid_dt = parsed[~bad_dt]
        if rule_cfg.get("min_date") is not None and not valid_dt.empty:
            early = valid_dt < rule_cfg["min_date"]
            if early.any():
                failed.loc[valid_dt.index[early]] = True
                reasons.append(f"{int(early.sum())} before min_date")
        if rule_cfg.get("max_date") is not None and not valid_dt.empty:
            late = valid_dt > rule_cfg["max_date"]
            if late.any():
                failed.loc[valid_dt.index[late]] = True
                reasons.append(f"{int(late.sum())} after max_date")
    elif rule == "allowed_values":
        allowed_set = set(rule_cfg.get("allowed_values", []))
        if allowed_set:
            bad_val = ~non_blank_vals.isin(allowed_set)
            if bad_val.any():
                failed.loc[non_blank_idx[bad_val]] = True
                reasons.append(f"{int(bad_val.sum())} disallowed value(s)")
    else:
        reasons.append(f"unknown rule '{rule}'")

    return failed, "; ".join(reasons) if reasons else "OK"


def run_validation(
    input_path: str | Path,
    rules_path: str | Path,
    reports_dir: str | Path,
    stop_on_fail: bool = True,
) -> dict[str, Any]:
    files = discover_input_files(input_path)
    if not files:
        raise FileNotFoundError(f"No supported input files found at: {input_path}")

    rules = load_rules(rules_path)
    out_dir = Path(reports_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    validation_results: list[dict[str, Any]] = []
    rules_applied_rows: list[dict[str, Any]] = []
    all_frames: list[pd.DataFrame] = []
    per_file_correction_masks: dict[str, pd.Series] = {}
    mandatory_failures: list[str] = []

    for file_path in files:
        df = load_source_file(file_path)
        fname = file_path.name
        n_rows = len(df)
        data_cols = list(df.columns)

        df_meta = df.copy()
        df_meta["_source_file"] = fname
        df_meta["_source_row"] = range(2, n_rows + 2)  # 1-based CSV row (header = 1)
        all_frames.append(df_meta)

        file_review_issue_mask = pd.Series(False, index=df.index)

        for col in data_cols:
            if col in rules:
                rule_cfg = rules[col]
            else:
                rule_cfg = {
                    "column_name": col,
                    "rule": "not_blank",
                    "required": False,
                    "severity": "review",
                    "allowed_values": [],
                    "min_value": None,
                    "max_value": None,
                    "min_date": None,
                    "max_date": None,
                    "pii": False,
                    "notes": "Inferred fallback rule for unconfigured column; requires review.",
                    "source": "inferred",
                }

            failed_mask, detail = validate_column(df[col], rule_cfg)
            failed_count = int(failed_mask.sum())

            if rule_cfg["source"] == "inferred":
                status = "REVIEW"
                detail = f"Unconfigured column ({detail})"
            elif failed_count == 0:
                status = "PASS"
            elif rule_cfg["severity"] == "mandatory":
                status = "FAIL"
                mandatory_failures.append(f"{fname} -> {col} ({rule_cfg['rule']}): {failed_count} failed [{detail}]")
            else:
                status = "REVIEW"
                file_review_issue_mask |= failed_mask

            validation_results.append({
                "source_file": fname,
                "column_name": col,
                "rule_applied": rule_cfg["rule"],
                "rule_source": rule_cfg["source"],
                "severity": rule_cfg["severity"],
                "rows_checked": n_rows,
                "failed_rows": failed_count,
                "status": status,
                "details": detail,
            })

            rules_applied_rows.append({
                "source_file": fname,
                "column_name": col,
                "rule_applied": rule_cfg["rule"],
                "required": rule_cfg["required"],
                "severity": rule_cfg["severity"],
                "pii_protected": rule_cfg["pii"],
                "rule_source": rule_cfg["source"],
                "notes": rule_cfg["notes"],
            })

        per_file_correction_masks[fname] = file_review_issue_mask

    combined = pd.concat(all_frames, ignore_index=True)
    data_cols_all = [c for c in combined.columns if not c.startswith("_")]

    # --- Duplicate detection (within-file and cross-file exact duplicates) ---
    within_dup_mask = combined.duplicated(subset=data_cols_all + ["_source_file"], keep="first")
    cross_dup_mask = combined.duplicated(subset=data_cols_all, keep="first")
    dup_rows = []
    for idx in combined.index[cross_dup_mask]:
        row = combined.loc[idx]
        reason = (
            "Exact duplicate record within same source file"
            if within_dup_mask.loc[idx]
            else "Exact duplicate record across source files"
        )
        dup_rows.append({
            "source_file": row["_source_file"],
            "source_row": int(row["_source_row"]),
            "txn_no": row.get("TXN_NO", ""),
            "party_code": row.get("PARTY_CODE", ""),
            "reason": reason,
            "review_status": "PENDING_REVIEW",
        })

    # --- Test / demo row detection (privacy-safe: NEVER outputs PII values) ---
    test_rows = []
    test_row_mask = pd.Series(False, index=combined.index)
    for idx, row in combined.iterrows():
        reasons = []
        for col in data_cols_all:
            val = str(row[col]).strip()
            if not val:
                continue
            if TEST_KEYWORD_RE.search(val):
                reasons.append(f"Column '{col}' matched test/demo keyword")
            if col.upper() in {"MOBILE", "PHONE"} and val in PLACEHOLDER_MOBILES:
                reasons.append(f"Column '{col}' contains placeholder digits")
        if reasons:
            test_row_mask.loc[idx] = True
            test_rows.append({
                "source_file": row["_source_file"],
                "source_row": int(row["_source_row"]),
                "txn_no": row.get("TXN_NO", ""),
                "party_code": row.get("PARTY_CODE", ""),
                "reason": "; ".join(reasons),
                "review_status": "PENDING_REVIEW",
            })

    # --- Row-level accounting & monthly reconciliation ---
    # Every raw row is placed into exactly ONE mutually exclusive bucket:
    # 1. set_aside: exact duplicate OR flagged test/demo row
    # 2. loaded_with_correction: not set aside, but has >=1 review-level data issue
    # 3. loaded: clean row ready for downstream tables
    set_aside_mask = cross_dup_mask | test_row_mask
    reconciliation_rows = []
    for fname, grp in combined.groupby("_source_file", sort=True):
        raw_count = len(grp)
        idx = grp.index
        n_set_aside = int(set_aside_mask.loc[idx].sum())
        n_dup_only = int((cross_dup_mask.loc[idx] & ~test_row_mask.loc[idx]).sum())
        n_test_only = int((test_row_mask.loc[idx] & ~cross_dup_mask.loc[idx]).sum())
        n_both = int((cross_dup_mask.loc[idx] & test_row_mask.loc[idx]).sum())

        corr_mask_local = per_file_correction_masks[fname].values
        not_set_aside_local = ~set_aside_mask.loc[idx].values
        n_loaded_corr = int((not_set_aside_local & corr_mask_local).sum())
        n_loaded_clean = int((not_set_aside_local & ~corr_mask_local).sum())

        reconciled = (n_loaded_clean + n_loaded_corr + n_set_aside) == raw_count
        reconciliation_rows.append({
            "source_file": fname,
            "raw_rows": raw_count,
            "loaded": n_loaded_clean,
            "loaded_with_correction": n_loaded_corr,
            "set_aside": n_set_aside,
            "set_aside_exact_duplicate_only": n_dup_only,
            "set_aside_test_row_only": n_test_only,
            "set_aside_both_dup_and_test": n_both,
            "reconciled": reconciled,
        })

    # --- Write all reports (strictly privacy-safe) ---
    res_df = pd.DataFrame(validation_results)
    rules_app_df = pd.DataFrame(rules_applied_rows)
    dup_df = pd.DataFrame(
        dup_rows,
        columns=["source_file", "source_row", "txn_no", "party_code", "reason", "review_status"],
    )
    test_df = pd.DataFrame(
        test_rows,
        columns=["source_file", "source_row", "txn_no", "party_code", "reason", "review_status"],
    )
    recon_df = pd.DataFrame(reconciliation_rows)

    summary_df = pd.DataFrame([{
        "files_processed": len(files),
        "total_raw_rows": int(recon_df["raw_rows"].sum()),
        "total_loaded": int(recon_df["loaded"].sum()),
        "total_loaded_with_correction": int(recon_df["loaded_with_correction"].sum()),
        "total_set_aside": int(recon_df["set_aside"].sum()),
        "exact_duplicate_rows": len(dup_df),
        "test_demo_rows": len(test_df),
        "checks_pass": int((res_df["status"] == "PASS").sum()),
        "checks_review": int((res_df["status"] == "REVIEW").sum()),
        "checks_fail": int((res_df["status"] == "FAIL").sum()),
        "all_files_reconciled": bool(recon_df["reconciled"].all()),
        "pipeline_status": "FAIL" if mandatory_failures else "PASS_WITH_REVIEW" if (res_df["status"] == "REVIEW").any() else "PASS",
    }])

    res_df.to_csv(out_dir / "validation_results.csv", index=False)
    rules_app_df.to_csv(out_dir / "validation_rules_applied.csv", index=False)
    dup_df.to_csv(out_dir / "duplicate_rows.csv", index=False)
    test_df.to_csv(out_dir / "test_rows.csv", index=False)
    recon_df.to_csv(out_dir / "row_reconciliation.csv", index=False)
    summary_df.to_csv(out_dir / "validation_summary.csv", index=False)

    # --- Console summary ---
    print("\n=== HarvestIQ Validation Summary ===")
    print(f"Files processed        : {len(files)}")
    print(f"Total raw rows         : {int(recon_df['raw_rows'].sum())}")
    print(f"Loaded (clean)         : {int(recon_df['loaded'].sum())}")
    print(f"Loaded w/ correction   : {int(recon_df['loaded_with_correction'].sum())}")
    print(f"Set aside (dup/test)   : {int(recon_df['set_aside'].sum())}")
    print(f"  - Exact duplicates   : {len(dup_df)}")
    print(f"  - Test/demo rows     : {len(test_df)}")
    print(f"Column checks          : PASS={int((res_df['status']=='PASS').sum())}, REVIEW={int((res_df['status']=='REVIEW').sum())}, FAIL={int((res_df['status']=='FAIL').sum())}")
    print(f"All files reconciled   : {bool(recon_df['reconciled'].all())}")
    print(f"Reports saved to       : {out_dir.resolve()}")

    if mandatory_failures and stop_on_fail:
        msg = "MANDATORY VALIDATION FAILED — Downstream processing halted:\n  - " + "\n  - ".join(mandatory_failures)
        print(f"\n[ERROR] {msg}", file=sys.stderr)
        raise SystemExit(1)

    return {
        "summary": summary_df.iloc[0].to_dict(),
        "mandatory_failures": mandatory_failures,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run HarvestIQ column-level validation, duplicate/test detection, and row reconciliation."
    )
    parser.add_argument(
        "--input",
        default="data/raw",
        help="Path to raw ledger directory or single file (default: data/raw)",
    )
    parser.add_argument(
        "--rules",
        default="validation_rules.csv",
        help="Path to validation_rules.csv (default: validation_rules.csv)",
    )
    parser.add_argument(
        "--reports",
        default="reports",
        help="Directory to write privacy-safe CSV reports (default: reports)",
    )
    args = parser.parse_args()
    run_validation(args.input, args.rules, args.reports, stop_on_fail=True)


if __name__ == "__main__":
    main()
