-- BRD R17: Storage loss — bags written off (from remarks) and standard monthly weight loss (Rule 4)
SELECT
    txn_month,
    ROUND(SUM(CASE WHEN txn_type = 'Purchase' THEN qty_qtl ELSE 0 END), 2) AS purchased_qtl,
    ROUND(SUM(rotten_bags), 0) AS bags_written_off,
    ROUND(SUM(rotten_qtl), 2) AS qtl_written_off,
    SUM(CASE WHEN LOWER(remarks) LIKE '%sprout%' THEN 1 ELSE 0 END) AS sprouting_flagged_txns,
    -- Rule 4: 1.0%/month for months 1-4 (Mar-Jun), 1.5%/month after (Jul-Nov)
    CASE
        WHEN txn_month BETWEEN '2026-03' AND '2026-06' THEN 0.010
        WHEN txn_month BETWEEN '2026-07' AND '2026-11' THEN 0.015
        ELSE 0.000
    END AS standard_monthly_weight_loss_rate
FROM clean_transactions
GROUP BY txn_month
ORDER BY txn_month;
