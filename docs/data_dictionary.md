# Data dictionary

## Raw files (`data/raw/*.csv`)

| File | Column | Meaning |
|------|--------|---------|
| customers | customer_id | customer key |
| | signup_date | day the account was created |
| | city | city of the customer (can be empty) |
| | channel | acquisition channel: organic, ads, social, referral (spelling is messy) |
| products | product_id, product_name | product key and name |
| | category | Electronics, Fashion, Home, Beauty, Sports, Books |
| | price | list price in VND |
| | cost | unit cost in VND |
| orders | order_id | order key (some rows are duplicated) |
| | customer_id | who ordered |
| | order_date | day of the order |
| | status | completed, cancelled, returned |
| | payment_method | cod (cash on delivery), card, ewallet |
| order_items | order_id, product_id | the product line |
| | quantity | units (some are 0 or negative: invalid) |
| | unit_price | price per unit at the time of the order, VND |
| | discount_pct | discount as a share of the line price (0.1 = 10%) |
| ab_test | user_id | experiment user |
| | variant | control or treatment |
| | exposed_date | day the user got the email (or not) |
| | converted_14d | 1 if the user ordered within 14 days |
| | revenue_14d_vnd | revenue of that order in VND (0 if not converted) |

## Main analysis tables

| Table | Column | Meaning |
|-------|--------|---------|
| fct_order_lines | line_id | surrogate key |
| | gross_revenue_vnd, discount_vnd, net_revenue_vnd, cogs_vnd | see metric_definitions.md |
| fct_orders | line_count, units | lines and units in the order |
| | gross_revenue_vnd ... gross_profit_vnd | sums over the lines |
| dim_customers | first_order_date, first_order_month | first COMPLETED order (null if the customer never bought) |
| | completed_orders, net_revenue_vnd | lifetime totals, completed orders only |
| stg_ab_test | is_in_both_variants | user was assigned to control and treatment |
| | has_full_window | exposed at least 14 days before the last order date in the data |
| rpt_monthly_kpis | order_month ... net_revenue_mom | one row per month |
| rpt_cohort_retention | cohort_month, month_index, cohort_size, active_customers, retention_rate | one row per cohort and month |
| rpt_channel_retention | channel, month_index, observable_customers, active_customers, retention_rate | only customers old enough for that month |
| rpt_rfm_customers | recency_days, frequency, monetary_vnd, r_score, f_score, m_score, segment | one row per buyer |

The CSV exports of all `rpt_*` tables are in `reports/tables/` and can be opened directly in Excel or
Power BI.
