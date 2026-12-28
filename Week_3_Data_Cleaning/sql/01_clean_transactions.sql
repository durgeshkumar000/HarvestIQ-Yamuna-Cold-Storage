-- Build clean transactions for all 12 months from the audited raw ledger.
-- Preserve unresolved rows and flags; exclude only documented set-aside rows.
CREATE OR REPLACE TABLE clean_transactions AS
WITH normalized AS (
 SELECT * REPLACE (
   CAST(try_strptime(trim(TXN_DATE), ['%Y-%m-%d','%d/%m/%y','%d/%m/%Y','%d-%m-%Y','%d-%b-%y','%d-%b-%Y']) AS DATE) AS TXN_DATE,
   CAST(try_strptime(trim(PAY_DATE), ['%Y-%m-%d','%d/%m/%y','%d/%m/%Y','%d-%m-%Y','%d-%b-%y','%d-%b-%Y']) AS DATE) AS PAY_DATE,
   CASE WHEN lower(trim(TYPE)) IN ('pur','purchase','kharid') THEN 'PUR' WHEN lower(trim(TYPE)) IN ('sale','bikri','nikasi-sale') THEN 'SALE' ELSE trim(TYPE) END AS TYPE,
   CASE WHEN lower(trim(VARIETY)) IN ('kufri pukhraj','pukhraj') THEN 'Pukhraj' WHEN lower(trim(VARIETY)) IN ('kufri bahar','bahar') THEN 'Bahar' ELSE trim(VARIETY) END AS VARIETY,
   CASE WHEN lower(trim(GRADE)) IN ('chhatta','small','kirri') THEN 'Kirri' WHEN lower(trim(GRADE)) IN ('gola','mid','medium') THEN 'Medium' WHEN lower(trim(GRADE)) IN ('large','bada','big','gulla') THEN 'Gulla' ELSE trim(GRADE) END AS GRADE,
   CASE WHEN lower(trim(MARKET)) IN ('agra','agra mandi') THEN 'Agra' ELSE nullif(trim(MARKET),'') END AS MARKET,
   CASE trim(CHAMBER) WHEN 'Ch-2' THEN '2' WHEN 'IV' THEN '4' ELSE nullif(trim(CHAMBER),'') END AS CHAMBER,
   try_cast(QTY AS DOUBLE) AS QTY, try_cast(RATE AS DOUBLE) AS RATE,
   try_cast(AMOUNT AS DOUBLE) AS AMOUNT, try_cast(BAGS AS DOUBLE) AS BAGS
 ) FROM raw_transactions WHERE row_status IN ('loaded','loaded with correction')
)
SELECT *, CASE lower(trim(UNIT)) WHEN 'bags' THEN QTY * 0.5 WHEN 'kg' THEN QTY / 100 WHEN 'qtl' THEN QTY END AS quantity_qtl
FROM normalized;
