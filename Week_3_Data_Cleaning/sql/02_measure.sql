-- Define payment delay and same-day Agra sale price gap exactly once.
-- Benchmark and confirmed sale rate must both be INR per quintal.
CREATE OR REPLACE VIEW transaction_measures AS
WITH benchmark AS (
 SELECT market_date, max_price, modal_price, min_price FROM agra_market_daily
), matched AS (
 SELECT c.*, r.sale_rate_qtl,
 CASE c.GRADE WHEN 'Gulla' THEN b.max_price WHEN 'Medium' THEN b.modal_price WHEN 'Kirri' THEN b.min_price END AS benchmark_price_qtl
 FROM clean_transactions c
 LEFT JOIN benchmark b ON c.TXN_DATE = b.market_date AND c.TYPE = 'SALE'
 LEFT JOIN confirmed_sale_rates r ON c.source_file = r.source_file AND c.source_row_number = r.source_row_number AND c.TYPE = 'SALE'
)
SELECT *, date_diff('day', TXN_DATE, PAY_DATE) AS payment_delay_days,
 CASE WHEN TYPE = 'SALE' THEN sale_rate_qtl - benchmark_price_qtl END AS price_gap
FROM matched;
