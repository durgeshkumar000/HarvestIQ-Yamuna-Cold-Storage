
-- Defines payment delay and internal price gap centrally.
-- Internal benchmark uses recorded Agra sales, not official mandi prices.

CREATE OR REPLACE VIEW transaction_measures AS

WITH prices AS (
    SELECT *,
        AMOUNT / NULLIF(qty_quintal, 0) AS price_per_quintal
    FROM clean_transactions
),

benchmark AS (
    SELECT
        TXN_DATE,
        GRADE,
        AVG(price_per_quintal) AS benchmark_price
    FROM prices
    WHERE MARKET = 'Agra'
      AND TYPE = 'SALE'
      AND price_per_quintal IS NOT NULL
    GROUP BY TXN_DATE, GRADE
    HAVING COUNT(*) > 1
)

SELECT
    p.*,
    b.benchmark_price,

    DATE_DIFF('day', p.TXN_DATE, p.PAY_DATE) AS payment_delay,

    CASE WHEN p.TYPE = 'SALE'
        THEN p.price_per_quintal - b.benchmark_price
    END AS internal_price_gap

FROM prices p
LEFT JOIN benchmark b
ON p.TXN_DATE = b.TXN_DATE
AND p.GRADE = b.GRADE;
