# Business questions

| ID | Question | Method | SQL / script | Output |
|----|----------|--------|--------------|--------|
| BQ01 | How does revenue change over time? Is it growth or seasonality? | Monthly KPIs, MoM with `LAG`, orders per active customer | `sql/03_kpis.sql` -> `rpt_monthly_kpis` | `monthly_trend.png` |
| BQ02 | Which category brings the most revenue, and how much of it is profit? | Revenue share and gross margin by category (from order lines) | `sql/03_kpis.sql` -> `rpt_category_kpis` | `category_revenue_margin.png` |
| BQ03 | Which acquisition channel brings loyal customers? | Cohort retention by channel, repeat buyer rate | `sql/04_cohort.sql`, `rpt_channel_kpis` | `channel_retention.png`, `cohort_heatmap.png` |
| BQ04 | Which customer segments are valuable, and who is slipping away? | RFM scoring and segments | `sql/05_rfm.sql` | `rfm_segments.png` |
| BQ05 | Which payment method has a high cancel rate? | Cancel rate by payment method | `sql/03_kpis.sql` -> `rpt_payment_status` | `cancel_rate_by_payment.png` |
| BQ06 | Did the email campaign improve conversion? | Assignment and window checks, SRM, z-test, CI, Welch t-test, sample size | `src/ab_test.py` | `ab_test_difference.png` |

Answers are in `reports/insights.md`.
