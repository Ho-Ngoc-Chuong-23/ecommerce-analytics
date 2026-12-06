-- 01_staging.sql
-- Clean the raw tables. One stg_ table per raw_ table, nothing is joined here.
-- Every rule below matches a problem injected in src/generate_data.py (add_dirt).

-- channel came with mixed case and spaces ('ADS', ' organic ') -> lower + trim
-- city is null for ~3% of customers -> 'Unknown' so they are not silently dropped by GROUP BY
CREATE OR REPLACE TABLE stg_customers AS
SELECT
    customer_id,
    CAST(signup_date AS DATE)                      AS signup_date,
    COALESCE(NULLIF(TRIM(city), ''), 'Unknown')    AS city,
    LOWER(TRIM(channel))                           AS channel
FROM raw_customers;

CREATE OR REPLACE TABLE stg_products AS
SELECT
    product_id,
    product_name,
    category,
    price AS list_price_vnd,
    cost  AS unit_cost_vnd
FROM raw_products;

-- ~1% of orders appear twice (exact copies). Keep one row per order_id.
CREATE OR REPLACE TABLE stg_orders AS
SELECT
    order_id,
    customer_id,
    CAST(order_date AS DATE)   AS order_date,
    LOWER(TRIM(status))        AS status,
    LOWER(TRIM(payment_method)) AS payment_method
FROM (
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_date) AS row_num
    FROM raw_orders
)
WHERE row_num = 1;

-- Lines with quantity <= 0 are invalid (~0.3%). They are dropped, not "fixed":
-- we cannot know the real quantity. The drop is counted in the README.
CREATE OR REPLACE TABLE stg_order_items AS
SELECT
    order_id,
    product_id,
    quantity,
    unit_price AS unit_price_vnd,
    discount_pct
FROM raw_order_items
WHERE quantity > 0
  AND unit_price > 0;

-- A/B test export. Three things are checked here, the statistics come later (src/ab_test.py):
--   1. exact duplicate rows -> DISTINCT
--   2. a user assigned to both variants is contaminated -> flagged, excluded from the analysis
--   3. conversion needs a full 14 day window -> flagged if the window is cut by the end of the data
CREATE OR REPLACE TABLE stg_ab_test AS
WITH unique_rows AS (
    SELECT DISTINCT
        user_id,
        LOWER(TRIM(variant))        AS variant,
        CAST(exposed_date AS DATE)  AS exposed_date,
        converted_14d,
        revenue_14d_vnd
    FROM raw_ab_test
),
variants_per_user AS (
    SELECT user_id, COUNT(DISTINCT variant) AS variant_count
    FROM unique_rows
    GROUP BY user_id
),
data_end AS (
    SELECT MAX(order_date) AS last_order_date FROM stg_orders
)
SELECT
    u.user_id,
    u.variant,
    u.exposed_date,
    u.converted_14d,
    u.revenue_14d_vnd,
    v.variant_count > 1                                         AS is_in_both_variants,
    u.exposed_date + 14 <= d.last_order_date                    AS has_full_window
FROM unique_rows u
JOIN variants_per_user v USING (user_id)
CROSS JOIN data_end d;
