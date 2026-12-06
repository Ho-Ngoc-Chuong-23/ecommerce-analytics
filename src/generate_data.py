"""Generate the synthetic shop data used in this project.

The data is simulated, on purpose:
  - I can plant known patterns and check that my SQL finds them (see docs/ground_truth.md)
  - I can inject the kind of dirt real data has, so the cleaning step has real work
  - no privacy or licence problems

Usage:
    python src/generate_data.py --seed 42 --customers 12000
"""
import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from config import RAW_DIR

DATA_START = date(2024, 1, 1)
DATA_END = date(2025, 12, 31)

CHANNELS = ["organic", "ads", "social", "referral"]
CHANNEL_SHARE = [0.35, 0.30, 0.20, 0.15]
ORDERS_PER_MONTH = {"organic": 0.35, "ads": 0.20, "social": 0.25, "referral": 0.45}
ACTIVE_MONTHS = {"organic": 14, "ads": 7, "social": 10, "referral": 18}  # average lifetime

CITIES = ["Ho Chi Minh", "Ha Noi", "Da Nang", "Hai Phong", "Can Tho", "Other"]
CITY_SHARE = [0.38, 0.30, 0.10, 0.06, 0.06, 0.10]

PAYMENT_METHODS = ["cod", "card", "ewallet"]
PAYMENT_SHARE = [0.45, 0.25, 0.30]
CANCEL_RATE = {"cod": 0.08, "card": 0.03, "ewallet": 0.03}
RETURN_RATE = 0.03

# relative demand per calendar month (11.11, 12.12, Christmas, 6.6, 9.9)
MONTH_DEMAND = {1: 1.0, 2: 0.9, 3: 0.9, 4: 0.95, 5: 1.0, 6: 1.15,
                7: 0.95, 8: 0.95, 9: 1.1, 10: 1.1, 11: 1.5, 12: 1.4}
SALE_MONTHS = {6, 9, 11, 12}

# category: (share of items, median list price in VND, cost as share of price, product count)
CATEGORIES = {
    "Electronics": (0.20, 3_500_000, 0.82, 25),
    "Fashion": (0.28, 350_000, 0.55, 35),
    "Home": (0.18, 600_000, 0.65, 25),
    "Beauty": (0.16, 250_000, 0.45, 20),
    "Sports": (0.10, 500_000, 0.62, 15),
    "Books": (0.08, 120_000, 0.70, 15),
}

# A/B test: email campaign, 14 day conversion window
AB_START = date(2025, 9, 1)
AB_BASELINE_RATE = 0.090
AB_TREATMENT_RATE = 0.105
AB_WINDOW_DAYS = 14


def build_products(rng):
    rows = []
    product_id = 1
    for category, (_, median_price, cost_share, how_many) in CATEGORIES.items():
        prices = np.round(rng.lognormal(np.log(median_price), 0.45, how_many) / 1000) * 1000
        for number, price in enumerate(prices, start=1):
            share = float(np.clip(rng.normal(cost_share, 0.04), 0.30, 0.95))
            rows.append((product_id, f"{category} item {number}", category,
                         int(price), int(price * share)))
            product_id += 1
    return pd.DataFrame(rows, columns=["product_id", "product_name", "category", "price", "cost"])


def build_customers_orders_items(rng, n_customers, products):
    n_days = (DATA_END - DATA_START).days
    calendar = [DATA_START + timedelta(days=d) for d in range(n_days + 1)]
    day_weight = np.array([MONTH_DEMAND[day.month] for day in calendar])

    category_names = list(CATEGORIES)
    category_share = np.array([CATEGORIES[c][0] for c in category_names])
    product_ids = products["product_id"].to_numpy()
    product_prices = products["price"].to_numpy()
    products_in = {c: np.flatnonzero((products["category"] == c).to_numpy()) for c in category_names}

    # more signups later in the period (the shop is growing): density grows linearly
    signup_day = np.floor(n_days * np.sqrt(rng.random(n_customers))).astype(int)
    channel = rng.choice(CHANNELS, n_customers, p=CHANNEL_SHARE)
    city = rng.choice(CITIES, n_customers, p=CITY_SHARE)
    customers = pd.DataFrame({
        "customer_id": np.arange(1, n_customers + 1),
        "signup_date": [calendar[d] for d in signup_day],
        "city": city,
        "channel": channel,
    })

    orders, items = [], []
    order_id = 1
    for i in range(n_customers):
        if rng.random() > 0.80:  # 20% of signups never buy
            continue
        first_day = min(int(signup_day[i]) + int(rng.integers(0, 4)), n_days)
        monthly_rate = rng.gamma(1.5, ORDERS_PER_MONTH[channel[i]] / 1.5)
        lifetime_days = int(rng.exponential(ACTIVE_MONTHS[channel[i]]) * 30)
        last_day = min(first_day + lifetime_days, n_days)

        order_days = [first_day]
        if last_day > first_day:
            repeat_orders = rng.poisson(monthly_rate * (last_day - first_day) / 30)
            if repeat_orders:
                weights = day_weight[first_day + 1:last_day + 1]
                order_days += list(rng.choice(np.arange(first_day + 1, last_day + 1),
                                              repeat_orders, p=weights / weights.sum()))

        for day in sorted(order_days):
            payment = str(rng.choice(PAYMENT_METHODS, p=PAYMENT_SHARE))
            draw = rng.random()
            if draw < CANCEL_RATE[payment]:
                status = "cancelled"
            elif draw < CANCEL_RATE[payment] + RETURN_RATE:
                status = "returned"
            else:
                status = "completed"
            orders.append((order_id, i + 1, calendar[day], status, payment))

            in_sale_month = calendar[day].month in SALE_MONTHS
            for _ in range(1 + min(int(rng.poisson(0.6)), 3)):
                category = str(rng.choice(category_names, p=category_share))
                row = int(rng.choice(products_in[category]))
                quantity = 1 if category == "Electronics" else 1 + int(rng.random() < 0.2)
                if in_sale_month:
                    discount = float(rng.choice([0, 0.1, 0.2, 0.3], p=[0.30, 0.30, 0.25, 0.15]))
                else:
                    discount = float(rng.choice([0, 0.05, 0.1], p=[0.75, 0.15, 0.10]))
                items.append((order_id, int(product_ids[row]), quantity,
                              int(product_prices[row]), discount))
            order_id += 1

    orders = pd.DataFrame(orders, columns=["order_id", "customer_id", "order_date",
                                           "status", "payment_method"])
    items = pd.DataFrame(items, columns=["order_id", "product_id", "quantity",
                                         "unit_price", "discount_pct"])
    return customers, orders, items


def build_ab_test(rng, n_users):
    """Experiment export: 50/50 split, one row per user, exposure spread over 4 months.

    Users exposed less than 14 days before the end of the data have an incomplete window,
    so their conversion is only partly observed (the analysis must leave them out).
    """
    span = (DATA_END - AB_START).days
    exposed = [AB_START + timedelta(days=int(d)) for d in rng.integers(0, span + 1, n_users)]
    variant = rng.choice(["control", "treatment"], n_users)
    rate = np.where(variant == "treatment", AB_TREATMENT_RATE, AB_BASELINE_RATE)
    days_observed = np.array([min(AB_WINDOW_DAYS, (DATA_END - d).days) for d in exposed])
    converted = (rng.random(n_users) < rate * days_observed / AB_WINDOW_DAYS).astype(int)
    revenue = np.round(rng.lognormal(np.log(420_000), 0.6, n_users) / 1000) * 1000
    return pd.DataFrame({
        "user_id": np.arange(1, n_users + 1),
        "variant": variant,
        "exposed_date": exposed,
        "converted_14d": converted,
        "revenue_14d_vnd": (revenue * converted).astype(int),
    })


def add_dirt(rng, customers, orders, items, ab_test):
    """Inject the problems that sql/01_staging.sql has to deal with."""
    customers = customers.copy()
    customers.loc[rng.random(len(customers)) < 0.03, "city"] = None

    spellings = {"organic": ["Organic", "ORGANIC", " organic "], "ads": ["Ads", "ADS", "ads "]}
    for channel, variants in spellings.items():
        picked = customers.index[(customers["channel"] == channel)
                                 & (rng.random(len(customers)) < 0.05)]
        customers.loc[picked, "channel"] = rng.choice(variants, len(picked))

    duplicated_orders = orders.sample(frac=0.01, random_state=1)
    orders = pd.concat([orders, duplicated_orders], ignore_index=True)

    items = items.copy()
    broken = items.index[rng.random(len(items)) < 0.003]
    items.loc[broken, "quantity"] = rng.choice([0, -1], len(broken))

    # A/B export: some exact duplicate rows, and a few users that were put in both groups
    repeated = ab_test.sample(frac=0.005, random_state=2)
    in_both = ab_test.sample(frac=0.004, random_state=3).copy()
    in_both["variant"] = np.where(in_both["variant"] == "control", "treatment", "control")
    ab_test = pd.concat([ab_test, repeated, in_both], ignore_index=True)

    return customers, orders, items, ab_test


def build_all_tables(seed, n_customers, n_ab_users):
    rng = np.random.default_rng(seed)
    products = build_products(rng)
    customers, orders, items = build_customers_orders_items(rng, n_customers, products)
    ab_test = build_ab_test(rng, n_ab_users)
    customers, orders, items, ab_test = add_dirt(rng, customers, orders, items, ab_test)
    return {"customers": customers, "products": products, "orders": orders,
            "order_items": items, "ab_test": ab_test}


def write_tables(tables, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(folder / f"{name}.csv", index=False)
        print(f"{name}.csv: {len(frame):,} rows")


def main():
    parser = argparse.ArgumentParser(description="Generate the synthetic shop data")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--customers", type=int, default=12000)
    parser.add_argument("--ab-users", type=int, default=12000)
    parser.add_argument("--out", default=str(RAW_DIR))
    args = parser.parse_args()
    write_tables(build_all_tables(args.seed, args.customers, args.ab_users), args.out)


if __name__ == "__main__":
    main()
