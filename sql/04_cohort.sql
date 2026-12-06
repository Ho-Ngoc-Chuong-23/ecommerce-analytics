-- 04_cohort.sql
-- Cohort = month of a customer's first completed order.
-- month_index 0 = the cohort month itself, 1 = next month, ...
-- "Retained in month k" = placed at least one completed order in month k.

-- Overall cohort table (used for the heatmap).
-- The grid has one row for every cohort x month that has already happened in the data.
-- Months with no active customer must show 0%, not a missing cell, so the grid is built first
-- and the activity is LEFT JOINed onto it.
CREATE OR REPLACE TABLE rpt_cohort_retention AS
WITH last_month AS (
    SELECT MAX(order_month) AS last_order_month FROM fct_orders
),
first_orders AS (
    SELECT customer_id, first_order_month AS cohort_month
    FROM dim_customers
    WHERE first_order_date IS NOT NULL
),
active_months AS (
    SELECT DISTINCT customer_id, order_month
    FROM fct_orders
    WHERE status = 'completed'
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS cohort_size
    FROM first_orders
    GROUP BY cohort_month
),
grid AS (
    SELECT s.cohort_month, k.month_index, s.cohort_size
    FROM cohort_size s
    CROSS JOIN (SELECT UNNEST(RANGE(0, 24)) AS month_index) k
    CROSS JOIN last_month l
    WHERE CAST(s.cohort_month + TO_MONTHS(CAST(k.month_index AS INTEGER)) AS DATE) <= l.last_order_month
),
cohort_activity AS (
    SELECT
        f.cohort_month,
        DATE_DIFF('month', f.cohort_month, a.order_month) AS month_index,
        COUNT(DISTINCT a.customer_id)                      AS active_customers
    FROM first_orders f
    JOIN active_months a USING (customer_id)
    GROUP BY f.cohort_month, month_index
)
SELECT
    g.cohort_month,
    g.month_index,
    g.cohort_size,
    COALESCE(c.active_customers, 0)                                  AS active_customers,
    ROUND(COALESCE(c.active_customers, 0) * 1.0 / g.cohort_size, 4)  AS retention_rate
FROM grid g
LEFT JOIN cohort_activity c USING (cohort_month, month_index)
ORDER BY g.cohort_month, g.month_index;

-- BQ03: retention by acquisition channel.
-- A customer only counts in month k if month k has already happened in the data
-- (otherwise recent cohorts would pull every curve down for no real reason).
CREATE OR REPLACE TABLE rpt_channel_retention AS
WITH last_month AS (
    SELECT MAX(order_month) AS last_order_month FROM fct_orders
),
first_orders AS (
    SELECT customer_id, channel, first_order_month AS cohort_month
    FROM dim_customers
    WHERE first_order_date IS NOT NULL
),
active_months AS (
    SELECT DISTINCT customer_id, order_month
    FROM fct_orders
    WHERE status = 'completed'
),
observable AS (
    SELECT f.customer_id, f.channel, f.cohort_month, k.month_index
    FROM first_orders f
    CROSS JOIN (SELECT UNNEST(RANGE(0, 13)) AS month_index) k
    CROSS JOIN last_month l
    WHERE CAST(f.cohort_month + TO_MONTHS(CAST(k.month_index AS INTEGER)) AS DATE) <= l.last_order_month
)
SELECT
    o.channel,
    o.month_index,
    COUNT(*)                                          AS observable_customers,
    COUNT(a.customer_id)                              AS active_customers,
    ROUND(COUNT(a.customer_id) * 1.0 / COUNT(*), 4)   AS retention_rate
FROM observable o
LEFT JOIN active_months a
    ON  a.customer_id = o.customer_id
    AND a.order_month = CAST(o.cohort_month + TO_MONTHS(CAST(o.month_index AS INTEGER)) AS DATE)
GROUP BY o.channel, o.month_index
ORDER BY o.channel, o.month_index;
