-- 05_rfm.sql
-- RFM segmentation (BQ04). Rules are fixed here so the result does not change between runs:
--   snapshot date = day after the last completed order in the data
--   window        = whole history up to the snapshot
--   population    = customers with at least one completed order
--
-- Recency   : days since last completed order        -> lower is better  (CASE thresholds)
-- Frequency : number of completed orders             -> higher is better (CASE thresholds)
-- Monetary  : total net revenue                      -> higher is better (NTILE(5))
--
-- CASE for R and F because many customers share the same value (e.g. frequency = 1).
-- NTILE would split identical values into different scores, which makes no sense.
-- Monetary is almost continuous, so NTILE is fine; customer_id breaks the rare ties.

CREATE OR REPLACE TABLE rpt_rfm_customers AS
WITH snapshot AS (
    SELECT MAX(order_date) + 1 AS snapshot_date
    FROM fct_orders
    WHERE status = 'completed'
),
base AS (
    SELECT
        o.customer_id,
        DATE_DIFF('day', MAX(o.order_date), s.snapshot_date) AS recency_days,
        COUNT(*)                                             AS frequency,
        SUM(o.net_revenue_vnd)                               AS monetary_vnd
    FROM fct_orders o
    CROSS JOIN snapshot s
    WHERE o.status = 'completed'
    GROUP BY o.customer_id, s.snapshot_date
),
scored AS (
    SELECT
        *,
        CASE WHEN recency_days <= 30  THEN 5
             WHEN recency_days <= 60  THEN 4
             WHEN recency_days <= 120 THEN 3
             WHEN recency_days <= 240 THEN 2
             ELSE 1 END                                       AS r_score,
        CASE WHEN frequency >= 6 THEN 5
             WHEN frequency >= 4 THEN 4
             WHEN frequency = 3  THEN 3
             WHEN frequency = 2  THEN 2
             ELSE 1 END                                       AS f_score,
        NTILE(5) OVER (ORDER BY monetary_vnd, customer_id)    AS m_score
    FROM base
)
SELECT
    *,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
        WHEN r_score >= 4 AND f_score <= 2 THEN 'Recent'
        WHEN r_score <= 2 AND f_score >= 3 THEN 'At risk'
        WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating'
        ELSE 'Needs attention'
    END AS segment
FROM scored;

CREATE OR REPLACE TABLE rpt_rfm_segments AS
SELECT
    segment,
    COUNT(*)                                                  AS customers,
    ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)          AS customer_share,
    ROUND(AVG(recency_days), 1)                               AS avg_recency_days,
    ROUND(AVG(frequency), 2)                                  AS avg_frequency,
    SUM(monetary_vnd)                                         AS net_revenue_vnd,
    ROUND(SUM(monetary_vnd) * 1.0 / SUM(SUM(monetary_vnd)) OVER (), 4) AS revenue_share
FROM rpt_rfm_customers
GROUP BY segment
ORDER BY net_revenue_vnd DESC;
