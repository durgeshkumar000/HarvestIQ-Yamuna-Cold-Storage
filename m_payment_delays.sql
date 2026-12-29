-- BRD R14: Days from purchase to payment to farmer; days from sale to payment by buyer
SELECT
    txn_month,
    txn_type,
    COUNT(*) AS total_txns,
    COUNT(payment_delay_days) AS paid_txns_with_valid_date,
    COUNT(*) - COUNT(payment_delay_days) AS unpaid_or_invalid_date_txns,
    ROUND(AVG(payment_delay_days), 2) AS avg_payment_delay_days,
    MIN(payment_delay_days) AS min_delay_days,
    MAX(payment_delay_days) AS max_delay_days
FROM clean_transactions
GROUP BY txn_month, txn_type
ORDER BY txn_month, txn_type;
