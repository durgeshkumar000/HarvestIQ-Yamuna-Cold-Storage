-- BRD R19 (Should-Have): Agra arrivals by week beside prices, March to November
SELECT
    DATE_TRUNC('week', CAST(price_date AS DATE)) AS week_start,
    ROUND(SUM(arrivals_tonnes), 2) AS total_arrivals_tonnes,
    ROUND(AVG(min_price_qtl), 2) AS avg_min_price_qtl,
    ROUND(AVG(modal_price_qtl), 2) AS avg_modal_price_qtl,
    ROUND(AVG(max_price_qtl), 2) AS avg_max_price_qtl
FROM daily_public_prices
WHERE LOWER(market) = 'agra'
  AND price_date BETWEEN '2026-03-01' AND '2026-11-30'
GROUP BY DATE_TRUNC('week', CAST(price_date AS DATE))
ORDER BY week_start;
