-- 03_kpis.sql
-- KPI tables. Formulas are defined once in docs/metric_definitions.md.
-- Revenue = net revenue of orders with status 'completed'. Orders-based rates use ALL statuses.

-- BQ01: how does revenue move over time?
CREATE OR REPLACE TABLE rpt_monthly_kpis AS
WITH monthly AS (
    SELECT
        order_month,
        COUNT(*)                        AS completed_orders,
        COUNT(DISTINCT customer_id)     AS active_customers,
        SUM(net_revenue_vnd)            AS net_revenue_vnd,
        SUM(gross_profit_vnd)           AS gross_profit_vnd,
        SUM(discount_vnd)               AS discount_vnd,
        SUM(gross_revenue_vnd)          AS gross_revenue_vnd
    FROM fct_orders
    WHERE status = 'completed'
    GROUP BY order_month
),
new_customers AS (
    SELECT first_order_month AS order_month, COUNT(*) AS new_customers
    FROM dim_customers
    WHERE first_order_date IS NOT NULL
    GROUP BY first_order_month
)
SELECT
    m.order_month,
    m.completed_orders,
    m.active_customers,
    -- sales are driven by customer growth AND by seasonality; this ratio isolates the second one
    ROUND(m.completed_orders * 1.0 / m.active_customers, 3)        AS orders_per_active_customer,
    COALESCE(n.new_customers, 0)                                   AS new_customers,
    m.net_revenue_vnd,
    m.gross_profit_vnd,
    ROUND(m.net_revenue_vnd * 1.0 / m.completed_orders, 0)         AS aov_vnd,
    ROUND(m.gross_profit_vnd * 1.0 / m.net_revenue_vnd, 4)         AS gross_margin,
    ROUND(m.discount_vnd * 1.0 / m.gross_revenue_vnd, 4)           AS discount_rate,
    -- LAG looks at the previous month in the ordered result; the first month has no previous value
    ROUND(m.net_revenue_vnd * 1.0
          / LAG(m.net_revenue_vnd) OVER (ORDER BY m.order_month) - 1, 4) AS net_revenue_mom
FROM monthly m
LEFT JOIN new_customers n USING (order_month)
ORDER BY m.order_month;

-- BQ02: which category brings the most revenue, and how much of it is profit?
-- Product-level numbers come from the LINES table (grain = product line).
CREATE OR REPLACE TABLE rpt_category_kpis AS
SELECT
    category,
    SUM(quantity)                                                       AS units,
    SUM(net_revenue_vnd)                                                AS net_revenue_vnd,
    ROUND(SUM(net_revenue_vnd) * 1.0 / SUM(SUM(net_revenue_vnd)) OVER (), 4) AS revenue_share,
    SUM(net_revenue_vnd) - SUM(cogs_vnd)                                AS gross_profit_vnd,
    ROUND((SUM(net_revenue_vnd) - SUM(cogs_vnd)) * 1.0 / SUM(net_revenue_vnd), 4) AS gross_margin
FROM fct_order_lines
WHERE status = 'completed'
GROUP BY category
ORDER BY net_revenue_vnd DESC;

-- BQ03 (part 1): channel quality in one table. Retention curves are in 04_cohort.sql.
CREATE OR REPLACE TABLE rpt_channel_kpis AS
SELECT
    channel,
    COUNT(*)                                                    AS signed_up_customers,
    COUNT(first_order_date)                                     AS buyers,
    ROUND(COUNT(first_order_date) * 1.0 / COUNT(*), 4)          AS buyer_rate,
    SUM(completed_orders)                                       AS completed_orders,
    SUM(net_revenue_vnd)                                        AS net_revenue_vnd,
    ROUND(SUM(net_revenue_vnd) * 1.0 / NULLIF(COUNT(first_order_date), 0), 0) AS revenue_per_buyer_vnd,
    ROUND(COUNT(*) FILTER (WHERE completed_orders >= 2) * 1.0
          / NULLIF(COUNT(first_order_date), 0), 4)              AS repeat_buyer_rate
FROM dim_customers
GROUP BY channel
ORDER BY net_revenue_vnd DESC;

CREATE OR REPLACE TABLE rpt_city_kpis AS
SELECT
    city,
    COUNT(*)                                                    AS signed_up_customers,
    COUNT(first_order_date)                                     AS buyers,
    SUM(completed_orders)                                       AS completed_orders,
    SUM(net_revenue_vnd)                                        AS net_revenue_vnd,
    ROUND(SUM(net_revenue_vnd) * 1.0 / NULLIF(COUNT(first_order_date), 0), 0) AS revenue_per_buyer_vnd
FROM dim_customers
GROUP BY city
ORDER BY net_revenue_vnd DESC;

-- BQ05: which payment method has the most cancelled orders? Denominator = all orders.
CREATE OR REPLACE TABLE rpt_payment_status AS
SELECT
    payment_method,
    COUNT(*)                                                    AS orders,
    COUNT(*) FILTER (WHERE status = 'cancelled')                AS cancelled_orders,
    COUNT(*) FILTER (WHERE status = 'returned')                 AS returned_orders,
    ROUND(COUNT(*) FILTER (WHERE status = 'cancelled') * 1.0 / COUNT(*), 4) AS cancel_rate,
    ROUND(COUNT(*) FILTER (WHERE status = 'returned') * 1.0 / COUNT(*), 4)  AS return_rate
FROM fct_orders
GROUP BY payment_method
ORDER BY cancel_rate DESC;
