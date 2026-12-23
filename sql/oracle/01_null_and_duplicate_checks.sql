-- Null and duplicate checks for a staging table before a warehouse load.
-- Replace STG_CUSTOMER and the column names with your staging table.
-- Each query returns rows only when a problem exists, so an empty
-- result means that check passed.

-- 1. Required columns must be populated.
SELECT customer_id, customer_name, email
FROM   stg_customer
WHERE  customer_id IS NULL
   OR  TRIM(customer_name) IS NULL
   OR  TRIM(email) IS NULL;

-- 2. Business key must be unique in the load.
SELECT customer_id, COUNT(*) AS row_count
FROM   stg_customer
GROUP  BY customer_id
HAVING COUNT(*) > 1;

-- 3. Exact duplicate rows (all checked columns identical).
SELECT customer_id, customer_name, email, signup_date, credit_limit,
       COUNT(*) AS row_count
FROM   stg_customer
GROUP  BY customer_id, customer_name, email, signup_date, credit_limit
HAVING COUNT(*) > 1;

-- 4. Null profile per column, for the load report.
SELECT COUNT(*)                                            AS total_rows,
       SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS null_customer_id,
       SUM(CASE WHEN email IS NULL THEN 1 ELSE 0 END)       AS null_email,
       SUM(CASE WHEN signup_date IS NULL THEN 1 ELSE 0 END) AS null_signup_date
FROM   stg_customer;
