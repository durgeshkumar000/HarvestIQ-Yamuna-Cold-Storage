-- BRD R18: Result of storing (margins), per quintal and in total (Rule 5: Rs 28/bag/month Mar-Nov)
WITH agg AS (
    SELECT
        variety_std AS variety,
        grade_std AS grade,
        ROUND(SUM(CASE WHEN txn_type = 'Purchase' THEN qty_qtl ELSE 0 END), 2) AS purchased_qtl,
        ROUND(SUM(CASE WHEN txn_type = 'Sale'     THEN qty_qtl ELSE 0 END), 2) AS sold_qtl,
        ROUND(SUM(CASE WHEN txn_type = 'Purchase' THEN bags_std ELSE 0 END), 0) AS purchased_bags,
        ROUND(SUM(rotten_qtl), 2) AS written_off_qtl,
        ROUND(SUM(CASE WHEN txn_type = 'Purchase' THEN amount_inr ELSE 0 END), 2) AS purchase_value_inr,
        ROUND(SUM(CASE WHEN txn_type = 'Sale'     THEN amount_inr ELSE 0 END), 2) AS sale_value_inr
    FROM clean_transactions
    GROUP BY variety_std, grade_std
)
SELECT
    variety,
    grade,
    purchased_qtl,
    sold_qtl,
    written_off_qtl,
    purchase_value_inr,
    sale_value_inr,
    ROUND(sale_value_inr - purchase_value_inr, 2) AS gross_trading_margin_inr,
    -- Estimated chamber cost (Rs 28/bag/month * avg 4 months held for own-account stock)
    ROUND(purchased_bags * 28.0 * 4.0, 2) AS est_chamber_cost_inr,
    ROUND((sale_value_inr - purchase_value_inr) - (purchased_bags * 28.0 * 4.0), 2) AS net_storage_result_inr,
    ROUND(
        ((sale_value_inr - purchase_value_inr) - (purchased_bags * 28.0 * 4.0))
        / NULLIF(sold_qtl, 0), 2
    ) AS net_result_per_qtl_inr
FROM agg
ORDER BY variety, grade;
