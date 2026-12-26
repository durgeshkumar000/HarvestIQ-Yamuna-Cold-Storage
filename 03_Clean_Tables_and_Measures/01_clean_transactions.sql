-- This file builds the clean transactions table
-- from the raw December 2025 transaction data.

CREATE OR REPLACE TABLE clean_transactions_dec_2025 AS
SELECT *
FROM raw_transactions_dec_2025;