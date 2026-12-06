# Planted patterns (ground truth)

The data is simulated by `src/generate_data.py`. These patterns are written into the generator on
purpose. They are used for one thing only: after the analysis is done, check whether the SQL found what
is really in the data. They are never used to adjust a query until it "looks right".

| # | Pattern in the generator | Where it is set | Where the analysis should find it |
|---|--------------------------|-----------------|-----------------------------------|
| 1 | Demand is higher in Nov and Dec (also a bit in Jun and Sep); discounts are bigger in Jun, Sep, Nov, Dec | `MONTH_DEMAND`, `SALE_MONTHS` | `rpt_monthly_kpis.orders_per_active_customer`, `discount_rate`, `gross_margin` |
| 2 | Customers from `ads` stay for a shorter time and buy less often than `referral` / `organic` | `ACTIVE_MONTHS`, `ORDERS_PER_MONTH` | `rpt_channel_retention`, `rpt_channel_kpis` |
| 3 | Cash on delivery: 8% cancelled; card and e-wallet: 3% | `CANCEL_RATE` | `rpt_payment_status` |
| 4 | Electronics: high price, cost is 82% of price. Beauty: cost is 45% of price | `CATEGORIES` | `rpt_category_kpis` |
| 5 | Email campaign: conversion 9.0% (control) vs 10.5% (treatment) | `AB_BASELINE_RATE`, `AB_TREATMENT_RATE` | `src/ab_test.py` |

Not planted, but a consequence worth noticing: total revenue grows a lot because the number of customers
grows (signups are generated with a rising density). That growth hides the seasonal effect, which is why
the seasonality check uses orders per active customer and not revenue.

## Problems injected into the raw files

| Problem | Size in the default dataset | Cleaned in |
|---------|-----------------------------|------------|
| Duplicate order rows | 246 of 24,851 order rows | `stg_orders` (ROW_NUMBER) |
| Missing city | 384 of 12,000 customers | `stg_customers` (labelled `Unknown`) |
| Channel spelled 'Ads', 'ADS', ' organic ' ... | 384 customers | `stg_customers` (LOWER, TRIM) |
| Order lines with quantity <= 0 | 113 of 39,405 lines | `stg_order_items` (dropped) |
| Users appearing in both A/B variants | 48 users | `stg_ab_test` (flagged), `ab_test.py` (excluded) |
| Users with an incomplete 14 day window | 1,426 users | `stg_ab_test` (flagged), `ab_test.py` (excluded) |
| Exact duplicate A/B rows | ~60 rows | `stg_ab_test` (DISTINCT) |

`make_report.py` prints a PASS-style table (`found` / `NOT FOUND`) at the end of `reports/insights.md`.
