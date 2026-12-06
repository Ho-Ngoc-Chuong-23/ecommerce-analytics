# Metric definitions

One definition per metric. Every SQL file and every number in the report follows this page.
All money is in VND, stored as whole numbers.

## Revenue chain (per order line, in `fct_order_lines`)

| Metric | Formula |
|--------|---------|
| Gross revenue | `quantity * unit_price` |
| Discount | `ROUND(gross revenue * discount_pct)` |
| Net revenue | `gross revenue - discount` |
| COGS | `quantity * unit_cost` (cost from `products`) |
| Gross profit | `net revenue - COGS` |
| Gross margin | `gross profit / net revenue` |
| Discount rate | `discount / gross revenue` |

Order-level values in `fct_orders` are the SUM of the lines of that order.

## Which orders count

- **Revenue, profit, AOV, active customers, retention, RFM:** only orders with `status = 'completed'`.
- **Cancelled** orders are not revenue (the goods were never delivered).
- **Returned** orders are not revenue either (the money goes back). Returns are not netted off later months:
  this is a simplification (see README, Limitations).
- **Cancel rate / return rate:** computed over ALL orders of that payment method.

## Customer metrics

| Metric | Definition |
|--------|------------|
| AOV | `net revenue / completed orders` in the period |
| Active customer (month) | customer with at least one completed order in that month |
| New customer (month) | customer whose FIRST completed order is in that month |
| Orders per active customer | `completed orders / active customers` in the month |
| MoM growth | `net revenue / net revenue of previous month - 1` |
| Buyer | customer with at least one completed order (a signup that never bought is not a buyer) |
| Repeat buyer rate | buyers with 2 or more completed orders / buyers |
| Revenue per buyer | `net revenue / buyers` |

## Cohort retention

- Cohort = month of the customer's first completed order.
- `month_index` 0 = cohort month, 1 = next month, ...
- Retention in month k = customers of the cohort with at least one completed order in month k / cohort size.
- A cell exists only if month k has already happened in the data. A customer is not counted as
  "lost" in a month that has not happened yet.

## RFM

- Snapshot date = day after the last completed order in the data.
- Window = whole history. Population = customers with at least one completed order.
- Recency (days since last completed order): `<=30` 5, `<=60` 4, `<=120` 3, `<=240` 2, else 1.
- Frequency (completed orders): `>=6` 5, `4-5` 4, `3` 3, `2` 2, `1` 1.
- Monetary (total net revenue): `NTILE(5)`, 5 = highest.
- Segments (R and F scores): Champions R>=4 & F>=4; Loyal R>=3 & F>=3; Recent R>=4 & F<=2;
  At risk R<=2 & F>=3; Hibernating R<=2 & F<=2; everything else Needs attention. Rules are applied in that order.
- The monetary score is calculated but not used in the segment rules; it is kept for filtering.

## A/B test

- Unit of analysis: user. Conversion = at least one order within 14 days of exposure (`converted_14d`).
- A user is kept only if (a) assigned to exactly one variant and (b) exposed at least 14 days
  before the last day of data.
- Test: two-sided two-proportion z-test, alpha 5%. CI: 95%, unpooled standard error.
- Revenue per user: Welch t-test, non-buyers count as 0.
- Sample ratio check: chi-square test against a 50/50 split.
- Sample size: 80% power, alpha 5%, minimum detectable difference 1.5 percentage points.
