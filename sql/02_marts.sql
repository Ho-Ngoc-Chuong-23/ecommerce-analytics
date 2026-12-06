-- 02_marts.sql
-- Analysis tables. Read docs/data_model.md first: the grain of each table is the important part.
--
--   fct_order_lines : 1 row per product line inside an order
--   fct_orders      : 1 row per order  (built FROM the lines, never by joining lines on top)
--   dim_customers   : 1 row per customer
--
-- Money columns are whole VND (BIGINT) so that sums reconcile exactly between tables.

CREATE OR REPLACE TABLE fct_order_lines AS
SELECT
    ROW_NUMBER() OVER (ORDER BY i.order_id, i.product_id, i.quantity, i.discount_pct) AS line_id,
    i.order_id,
    o.customer_id,
    o.order_date,
    CAST(DATE_TRUNC('month', o.order_date) AS DATE)             AS order_month,
    o.status,
    o.payment_method,
    i.product_id,
    p.category,
    i.quantity,
    CAST(i.quantity * i.unit_price_vnd AS BIGINT)                AS gross_revenue_vnd,
    CAST(ROUND(i.quantity * i.unit_price_vnd * i.discount_pct) AS BIGINT) AS discount_vnd,
    CAST(i.quantity * i.unit_price_vnd AS BIGINT)
        - CAST(ROUND(i.quantity * i.unit_price_vnd * i.discount_pct) AS BIGINT) AS net_revenue_vnd,
    CAST(i.quantity * p.unit_cost_vnd AS BIGINT)                 AS cogs_vnd
FROM stg_order_items i
JOIN stg_orders   o USING (order_id)
JOIN stg_products p USING (product_id);

-- Orders are summed from the lines FIRST, then joined 1:1 to the order header.
-- Joining header x lines and then summing an order-level column would repeat it once per line.
-- Orders that lost all their lines in staging are left out (no revenue to analyse).
CREATE OR REPLACE TABLE fct_orders AS
WITH line_totals AS (
    SELECT
        order_id,
        COUNT(*)                AS line_count,
        SUM(quantity)           AS units,
        SUM(gross_revenue_vnd)  AS gross_revenue_vnd,
        SUM(discount_vnd)       AS discount_vnd,
        SUM(net_revenue_vnd)    AS net_revenue_vnd,
        SUM(cogs_vnd)           AS cogs_vnd
    FROM fct_order_lines
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.customer_id,
    o.order_date,
    CAST(DATE_TRUNC('month', o.order_date) AS DATE) AS order_month,
    o.status,
    o.payment_method,
    t.line_count,
    t.units,
    t.gross_revenue_vnd,
    t.discount_vnd,
    t.net_revenue_vnd,
    t.cogs_vnd,
    t.net_revenue_vnd - t.cogs_vnd AS gross_profit_vnd
FROM stg_orders o
JOIN line_totals t USING (order_id);

-- first_order_* use completed orders only: a cancelled order is not a customer acquisition.
CREATE OR REPLACE TABLE dim_customers AS
WITH completed AS (
    SELECT
        customer_id,
        MIN(order_date)         AS first_order_date,
        MAX(order_date)         AS last_order_date,
        COUNT(*)                AS completed_orders,
        SUM(net_revenue_vnd)    AS net_revenue_vnd
    FROM fct_orders
    WHERE status = 'completed'
    GROUP BY customer_id
)
SELECT
    c.customer_id,
    c.signup_date,
    c.city,
    c.channel,
    k.first_order_date,
    CAST(DATE_TRUNC('month', k.first_order_date) AS DATE) AS first_order_month,
    k.last_order_date,
    COALESCE(k.completed_orders, 0) AS completed_orders,
    COALESCE(k.net_revenue_vnd, 0)  AS net_revenue_vnd
FROM stg_customers c
LEFT JOIN completed k USING (customer_id);
