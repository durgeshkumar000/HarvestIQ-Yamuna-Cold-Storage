-- BRD R12: Average purchase price per quintal by day, variety, and size against Agra benchmark price
-- Rule 3: Gulla -> Agra max_price, Medium -> Agra modal_price, Kirri -> Agra min_price
SELECT
    t.txn_date,
    t.variety_std AS variety,
    t.grade_std AS grade,
    COUNT(*) AS purchase_txns,
    ROUND(SUM(t.qty_qtl), 2) AS total_qty_qtl,
    ROUND(SUM(t.amount_inr) / NULLIF(SUM(t.qty_qtl), 0), 2) AS avg_purchase_price_per_qtl,
    ROUND(AVG(
        CASE t.grade_std
            WHEN 'Gulla'  THEN p.max_price_qtl
            WHEN 'Medium' THEN p.modal_price_qtl
            WHEN 'Kirri'  THEN p.min_price_qtl
            ELSE p.modal_price_qtl
        END
    ), 2) AS agra_benchmark_price_per_qtl,
    ROUND(
        (SUM(t.amount_inr) / NULLIF(SUM(t.qty_qtl), 0))
        - AVG(
            CASE t.grade_std
                WHEN 'Gulla'  THEN p.max_price_qtl
                WHEN 'Medium' THEN p.modal_price_qtl
                WHEN 'Kirri'  THEN p.min_price_qtl
                ELSE p.modal_price_qtl
            END
        ), 2
    ) AS price_diff_vs_agra_inr_per_qtl
FROM clean_transactions t
LEFT JOIN daily_public_prices p
    ON t.txn_date = p.price_date
   AND LOWER(p.market) = 'agra'
WHERE t.txn_type = 'Purchase'
GROUP BY t.txn_date, t.variety_std, t.grade_std
ORDER BY t.txn_date, t.variety_std, t.grade_std;
