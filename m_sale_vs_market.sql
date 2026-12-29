-- BRD R13: Average sale price per quintal against the modal price of the market sold in
SELECT
    t.txn_date,
    t.market_std AS market,
    t.variety_std AS variety,
    t.grade_std AS grade,
    COUNT(*) AS sale_txns,
    ROUND(SUM(t.qty_qtl), 2) AS total_qty_qtl,
    ROUND(SUM(t.amount_inr) / NULLIF(SUM(t.qty_qtl), 0), 2) AS avg_sale_price_per_qtl,
    ROUND(AVG(p.modal_price_qtl), 2) AS market_modal_price_per_qtl,
    ROUND(
        (SUM(t.amount_inr) / NULLIF(SUM(t.qty_qtl), 0)) - AVG(p.modal_price_qtl), 2
    ) AS price_diff_vs_market_inr_per_qtl
FROM clean_transactions t
LEFT JOIN daily_public_prices p
    ON t.txn_date = p.price_date
   AND LOWER(t.market_std) = LOWER(p.market)
WHERE t.txn_type = 'Sale'
GROUP BY t.txn_date, t.market_std, t.variety_std, t.grade_std
ORDER BY t.txn_date, t.market_std, t.variety_std, t.grade_std;
