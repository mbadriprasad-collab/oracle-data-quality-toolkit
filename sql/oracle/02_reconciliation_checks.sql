-- Source-to-target reconciliation after an ETL load.
-- Replace the table and column names with your source and target.
-- Run these after every load and record the results in the audit table
-- created by 03_load_audit.sql.

-- 1. Row-count reconciliation.
SELECT (SELECT COUNT(*) FROM stg_customer) AS source_rows,
       (SELECT COUNT(*) FROM dim_customer) AS target_rows,
       (SELECT COUNT(*) FROM stg_customer)
         - (SELECT COUNT(*) FROM dim_customer) AS difference
FROM   dual;

-- 2. Keys present in source but missing in target.
SELECT s.customer_id
FROM   stg_customer s
WHERE  NOT EXISTS (
         SELECT 1
         FROM   dim_customer t
         WHERE  t.customer_id = s.customer_id
       );

-- 3. Keys in target that did not come from this source
--    (expected only when the target holds history from earlier loads).
SELECT t.customer_id
FROM   dim_customer t
WHERE  NOT EXISTS (
         SELECT 1
         FROM   stg_customer s
         WHERE  s.customer_id = t.customer_id
       );

-- 4. Control-total reconciliation on a numeric measure.
SELECT (SELECT NVL(SUM(credit_limit), 0) FROM stg_customer) AS source_total,
       (SELECT NVL(SUM(credit_limit), 0) FROM dim_customer) AS target_total
FROM   dual;
