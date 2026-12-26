-- This file contains reusable business measure definitions.
-- Each measure will be defined in one place only.
CREATE OR REPLACE VIEW transaction_measures_dec_2025 AS
WITH parsed_dates AS (
    SELECT
        *,
        TRY_STRPTIME(TXN_DATE, [
            '%d/%m/%y', '%d-%m-%Y', '%Y-%m-%d',
            '%d-%b-%y', '%d-%m-%y'
        ])::DATE AS txn_date_parsed,
        TRY_STRPTIME(PAY_DATE, [
            '%d/%m/%y', '%d-%m-%Y', '%Y-%m-%d',
            '%d-%b-%y', '%d-%m-%y'
        ])::DATE AS pay_date_parsed
    FROM clean_transactions_dec_2025
)
SELECT
    *,
    DATE_DIFF('day', txn_date_parsed, pay_date_parsed)
        AS payment_delay_days
FROM parsed_dates;
-- Price gap in INR per quintal.
CREATE OR REPLACE MACRO price_gap(transaction_price_per_qtl, mandi_modal_price_per_qtl) AS
    (transaction_price_per_qtl - mandi_modal_price_per_qtl);
