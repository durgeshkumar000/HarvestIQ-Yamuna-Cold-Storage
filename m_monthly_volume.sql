-- BRD R15: Volume bought and sold by month (in quintals and 50 kg bags)
SELECT
    txn_month,
    ROUND(SUM(CASE WHEN txn_type = 'Purchase' THEN qty_qtl ELSE 0 END), 2) AS purchase_qtl,
    ROUND(SUM(CASE WHEN txn_type = 'Sale'     THEN qty_qtl ELSE 0 END), 2) AS sale_qtl,
    ROUND(SUM(CASE WHEN txn_type = 'Purchase' THEN bags_std ELSE 0 END), 0) AS purchase_bags,
    ROUND(SUM(CASE WHEN txn_type = 'Sale'     THEN bags_std ELSE 0 END), 0) AS sale_bags
FROM clean_transactions
GROUP BY txn_month
ORDER BY txn_month;
