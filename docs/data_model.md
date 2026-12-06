# Data model and grain

```
raw_*  --(01_staging.sql)-->  stg_*  --(02_marts.sql)-->  fct_* / dim_*  --(03..05)-->  rpt_*
```

| Table | Grain (one row per ...) | Built from |
|-------|-------------------------|------------|
| `raw_customers`, `raw_products`, `raw_orders`, `raw_order_items`, `raw_ab_test` | row of the CSV file, untouched | `data/raw/*.csv` |
| `stg_customers` | customer | `raw_customers` |
| `stg_products` | product | `raw_products` |
| `stg_orders` | order | `raw_orders` (duplicates removed) |
| `stg_order_items` | product line inside an order | `raw_order_items` (invalid lines removed) |
| `stg_ab_test` | user x variant | `raw_ab_test` (+ two flag columns) |
| `fct_order_lines` | product line inside an order | `stg_order_items` + `stg_orders` + `stg_products` |
| `fct_orders` | order | `stg_orders` + sum of `fct_order_lines` |
| `dim_customers` | customer | `stg_customers` + completed orders |
| `rpt_*` | see the comment at the top of each query | `fct_*`, `dim_*` |

## The rule that prevents double counting

An order has several lines. If you join `fct_orders` to `fct_order_lines` and then sum an ORDER level
column, each order is counted once per line:

| order_id | order net revenue | line | after JOIN, SUM of order net revenue |
|----------|-------------------|------|--------------------------------------|
| 1001 | 1,000,000 | line 1 | 1,000,000 |
| 1001 | 1,000,000 | line 2 | 1,000,000 |
| 1001 | 1,000,000 | line 3 | 1,000,000 |
| | | total | **3,000,000** (real: 1,000,000) |

So:

- Order level questions (revenue per month, AOV, cancel rate, retention) use `fct_orders`.
- Product level questions (revenue per category, units) use `fct_order_lines`.
- Never sum an order level column after joining lines. If both are needed, aggregate the lines first,
  as `fct_orders` does.

`tests/test_marts_and_kpis.py` checks this in two ways: the totals of both tables are equal, and the
wrong join gives a larger (wrong) total.

## Relationships

```
customers 1 --- * orders 1 --- * order_items * --- 1 products
```

`ab_test` is a separate experiment export. Its `user_id` is not linked to `customers.customer_id`
(see Limitations in the README).
