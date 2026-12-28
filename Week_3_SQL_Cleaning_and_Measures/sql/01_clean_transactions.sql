
-- Builds standardized clean transactions from raw data.

CREATE OR REPLACE TABLE clean_transactions AS
SELECT * REPLACE (
    CAST(TRY_STRPTIME(TRIM(TXN_DATE), [
        '%d/%m/%y', '%d/%m/%Y', '%d-%m-%Y',
        '%Y-%m-%d', '%d-%b-%y', '%d-%b-%Y'
    ]) AS DATE) AS TXN_DATE,

    CAST(TRY_STRPTIME(TRIM(PAY_DATE), [
        '%d/%m/%y', '%d/%m/%Y', '%d-%m-%Y',
        '%Y-%m-%d', '%d-%b-%y', '%d-%b-%Y'
    ]) AS DATE) AS PAY_DATE,


    CASE
        WHEN TYPE IN ('PUR', 'Purchase', 'Kharid') THEN 'PUR'
        WHEN TYPE IN ('Bikri', 'Sale', 'Nikasi-Sale') THEN 'SALE'
        ELSE TYPE
    END AS TYPE,

    CASE
        WHEN GRADE IN ('Large', 'Gulla', 'Big', 'Bada') THEN 'Gulla'
        WHEN GRADE IN ('Mid', 'Gola', 'Medium') THEN 'Medium'
        WHEN GRADE IN ('Chhatta', 'Kirri', 'Small') THEN 'Kirri'
        ELSE GRADE
    END AS GRADE,

    CASE
        WHEN MARKET IN ('Agra', 'AGRA', 'Agra Mandi') THEN 'Agra'
        ELSE MARKET
    END AS MARKET,

    CASE
        WHEN CHAMBER = 'IV' THEN '4'
        WHEN CHAMBER = 'Ch-2' THEN '2'
        ELSE CHAMBER
    END AS CHAMBER

),

    CASE
        WHEN UNIT = 'Bags' THEN QTY * 0.5
        WHEN UNIT = 'Kg' THEN QTY / 100.0
        WHEN UNIT = 'Qtl' THEN QTY
        ELSE NULL
    END AS qty_quintal

FROM raw_transactions
WHERE COALESCE(LOWER(TRIM(PARTY_NAME)), '')
      NOT IN ('demo', 'test', 'test entry');
