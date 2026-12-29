-- BRD R16: Stock held on own account at the end of each month, by chamber where known
WITH monthly_flow AS (
    SELECT
        txn_month,
        chamber_std AS chamber,
        ROUND(SUM(CASE WHEN txn_type = 'Purchase' THEN qty_qtl ELSE 0 END), 2) AS purchased_qtl,
        ROUND(SUM(CASE WHEN txn_type = 'Sale'     THEN qty_qtl ELSE 0 END), 2) AS sold_qtl,
        ROUND(SUM(rotten_qtl), 2) AS written_off_qtl
    FROM clean_transactions
    GROUP BY txn_month, chamber_std
)
SELECT
    txn_month,
    chamber,
    purchased_qtl,
    sold_qtl,
    written_off_qtl,
    ROUND(purchased_qtl - sold_qtl - written_off_qtl, 2) AS net_monthly_change_qtl,
    ROUND(SUM(purchased_qtl - sold_qtl - written_off_qtl) OVER (
        PARTITION BY chamber ORDER BY txn_month
    ), 2) AS cumulative_closing_stock_qtl
FROM monthly_flow
ORDER BY txn_month, chamber;
