"""
Automated Unit & End-to-End Tests for HarvestIQ Week 2 Validation Pipeline.
Works with both `python -m unittest -v` and `pytest -v`.
"""

import tempfile
import unittest
from pathlib import Path
import pandas as pd

from validate import run_validation

RULES_PATH = Path(__file__).resolve().parent.parent / "validation_rules.csv"


def _base_row(**overrides):
    row = {
        "TXN_NO": "YC10001",
        "TXN_DATE": "2026-03-01",
        "TYPE": "Purchase",
        "PARTY_CODE": "F1001",
        "PARTY_NAME": "Ramesh Kumar",
        "MOBILE": "9876543210",
        "VILLAGE": "Achhnera",
        "VARIETY": "Pukhraj",
        "GRADE": "Gulla",
        "QTY": "100",
        "UNIT": "Bags",
        "RATE": "800",
        "AMOUNT": "40000",
        "MARKET": "Gate",
        "PAY_DATE": "2026-03-05",
        "REMARKS": "",
        "CHAMBER": "1",
        "BAGS": "100",
    }
    row.update(overrides)
    return row


class TestHarvestIQValidation(unittest.TestCase):
    def test_clean_data_passes_and_reconciles(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw_dir = Path(tmp) / "raw"
            rep_dir = Path(tmp) / "reports"
            raw_dir.mkdir()
            pd.DataFrame([_base_row(), _base_row(TXN_NO="YC10002")]).to_csv(
                raw_dir / "YCS_ledger_2026_03.csv", index=False
            )
            result = run_validation(raw_dir, RULES_PATH, rep_dir, stop_on_fail=True)
            self.assertEqual(result["summary"]["pipeline_status"], "PASS")
            self.assertEqual(result["summary"]["total_raw_rows"], 2)
            self.assertEqual(result["summary"]["total_loaded"], 2)
            self.assertTrue(result["summary"]["all_files_reconciled"])

    def test_mandatory_failure_stops_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw_dir = Path(tmp) / "raw"
            rep_dir = Path(tmp) / "reports"
            raw_dir.mkdir()
            pd.DataFrame([_base_row(QTY="-50")]).to_csv(
                raw_dir / "YCS_ledger_2026_03.csv", index=False
            )
            with self.assertRaises(SystemExit) as cm:
                run_validation(raw_dir, RULES_PATH, rep_dir, stop_on_fail=True)
            self.assertEqual(cm.exception.code, 1)
            summary = pd.read_csv(rep_dir / "validation_summary.csv")
            self.assertEqual(summary.loc[0, "pipeline_status"], "FAIL")
            self.assertGreaterEqual(summary.loc[0, "checks_fail"], 1)

    def test_unknown_column_flagged_as_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw_dir = Path(tmp) / "raw"
            rep_dir = Path(tmp) / "reports"
            raw_dir.mkdir()
            row = _base_row()
            row["EXTRA_COL"] = "some_val"
            pd.DataFrame([row]).to_csv(raw_dir / "YCS_ledger_2026_03.csv", index=False)
            run_validation(raw_dir, RULES_PATH, rep_dir, stop_on_fail=True)
            res = pd.read_csv(rep_dir / "validation_results.csv")
            extra = res[res["column_name"] == "EXTRA_COL"]
            self.assertEqual(len(extra), 1)
            self.assertEqual(extra.iloc[0]["status"], "REVIEW")
            self.assertEqual(extra.iloc[0]["rule_source"], "inferred")

    def test_within_file_and_cross_file_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw_dir = Path(tmp) / "raw"
            rep_dir = Path(tmp) / "reports"
            raw_dir.mkdir()
            r1 = _base_row(TXN_NO="YC20001")
            r2 = _base_row(TXN_NO="YC20002")
            pd.DataFrame([r1, r1, r2]).to_csv(raw_dir / "YCS_ledger_2026_01.csv", index=False)
            pd.DataFrame([r2]).to_csv(raw_dir / "YCS_ledger_2026_02.csv", index=False)
            run_validation(raw_dir, RULES_PATH, rep_dir, stop_on_fail=True)
            dups = pd.read_csv(rep_dir / "duplicate_rows.csv")
            self.assertEqual(len(dups), 2)
            self.assertTrue(any("within same source file" in r for r in dups["reason"]))
            self.assertTrue(any("across source files" in r for r in dups["reason"]))

    def test_test_rows_and_pii_exclusion(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw_dir = Path(tmp) / "raw"
            rep_dir = Path(tmp) / "reports"
            raw_dir.mkdir()
            secret_name = "Suresh SecretFarmer"
            secret_mobile = "9123456789"
            rows = [
                _base_row(TXN_NO="YC30001", PARTY_NAME=secret_name, MOBILE=secret_mobile),
                _base_row(TXN_NO="YC30002", PARTY_NAME="Test Farmer Demo", MOBILE="9999999999"),
            ]
            pd.DataFrame(rows).to_csv(raw_dir / "YCS_ledger_2026_04.csv", index=False)
            run_validation(raw_dir, RULES_PATH, rep_dir, stop_on_fail=True)
            test_rep = pd.read_csv(rep_dir / "test_rows.csv")
            self.assertEqual(len(test_rep), 1)
            self.assertEqual(test_rep.iloc[0]["txn_no"], "YC30002")
            for report_file in rep_dir.glob("*.csv"):
                content = report_file.read_text(encoding="utf-8")
                self.assertNotIn(secret_name, content)
                self.assertNotIn(secret_mobile, content)
                self.assertNotIn("Test Farmer Demo", content)

    def test_end_to_end_row_reconciliation_with_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw_dir = Path(tmp) / "raw"
            rep_dir = Path(tmp) / "reports"
            raw_dir.mkdir()
            rows = [
                _base_row(TXN_NO="YC40001"),
                _base_row(TXN_NO="YC40002", PAY_DATE="2026-02-30"),
                _base_row(TXN_NO="YC40003", PARTY_NAME="Dummy Entry"),
                _base_row(TXN_NO="YC40003", PARTY_NAME="Dummy Entry"),
            ]
            pd.DataFrame(rows).to_csv(raw_dir / "YCS_ledger_2026_05.csv", index=False)
            run_validation(raw_dir, RULES_PATH, rep_dir, stop_on_fail=True)
            recon = pd.read_csv(rep_dir / "row_reconciliation.csv")
            self.assertEqual(len(recon), 1)
            row = recon.iloc[0]
            self.assertEqual(row["raw_rows"], 4)
            self.assertEqual(row["loaded"], 1)
            self.assertEqual(row["loaded_with_correction"], 1)
            self.assertEqual(row["set_aside"], 2)
            self.assertEqual(row["set_aside_both_dup_and_test"], 1)
            self.assertTrue(bool(row["reconciled"]))


if __name__ == "__main__":
    unittest.main()
