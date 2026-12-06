"""Draw the charts and write reports/insights.md from the tables exported by build_warehouse.py.

Every number in insights.md comes from reports/tables/*, so the text cannot drift away from
the data. The last section compares the results with the patterns planted in the data
(docs/ground_truth.md). It only reports PASS / NOT FOUND, it never changes a result.

Usage:
    python src/make_report.py
"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from config import IMAGES_DIR, REPORT_PATH, TABLES_DIR  # noqa: E402

BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
YELLOW = "#f2a600"
GREY = "#b5b5b5"
INK = "#191919"
INK_SOFT = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK_SOFT,
    "xtick.color": INK_SOFT, "ytick.color": INK_SOFT, "text.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 130,
    "axes.titleweight": "bold", "axes.titlesize": 11, "axes.titlelocation": "left",
})


def read_table(name):
    return pd.read_csv(TABLES_DIR / f"{name}.csv")


def money_bn(value):
    return f"{value / 1e9:,.2f} bn VND"


def percent(value, digits=1):
    return f"{value * 100:.{digits}f}%"


def markdown_table(frame):
    header = "| " + " | ".join(frame.columns) + " |"
    divider = "|" + "---|" * len(frame.columns)
    rows = ["| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join([header, divider, *rows])


def ranked_text(series, fmt):
    """'a 12.0%, b 10.0%' sorted from the highest value to the lowest."""
    return ", ".join(f"{name} {fmt(value)}" for name, value in series.sort_values(ascending=False).items())


def tidy_axis(ax, grid_axis="y"):
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(IMAGES_DIR / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------- charts ----------

def chart_monthly_trend(monthly):
    months = pd.to_datetime(monthly["order_month"])
    peak = months.dt.month.isin([11, 12])
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)

    top.plot(months, monthly["net_revenue_vnd"] / 1e9, color=BLUE, linewidth=2)
    top.set_title("Net revenue per month (completed orders)")
    top.set_ylabel("billion VND")
    tidy_axis(top)

    colors = np.where(peak, ORANGE, BLUE)
    bottom.bar(months, monthly["orders_per_active_customer"], width=20, color=colors)
    bottom.set_ylim(1.0, monthly["orders_per_active_customer"].max() * 1.03)
    bottom.set_title("Orders per active customer (orange = November and December)")
    bottom.set_ylabel("orders")
    tidy_axis(bottom)
    save(fig, "monthly_trend.png")


def chart_category(category):
    ordered = category.sort_values("net_revenue_vnd")
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
    left.barh(ordered["category"], ordered["revenue_share"] * 100, color=BLUE)
    left.set_title("Share of net revenue (%)")
    right.barh(ordered["category"], ordered["gross_margin"] * 100, color=ORANGE)
    right.set_title("Gross margin (%)")
    for ax, column in ((left, "revenue_share"), (right, "gross_margin")):
        for position, value in enumerate(ordered[column]):
            ax.text(value * 100 + 0.8, position, f"{value * 100:.1f}", va="center", fontsize=9)
        tidy_axis(ax, "x")
        ax.set_xlim(0, ax.get_xlim()[1] * 1.12)
    save(fig, "category_revenue_margin.png")


def chart_payment(payment):
    ordered = payment.sort_values("cancel_rate", ascending=False)
    colors = [ORANGE if i == 0 else BLUE for i in range(len(ordered))]
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.bar(ordered["payment_method"], ordered["cancel_rate"] * 100, color=colors, width=0.55)
    for position, value in enumerate(ordered["cancel_rate"]):
        ax.text(position, value * 100 + 0.15, f"{value * 100:.1f}%", ha="center", fontsize=9)
    ax.set_title("Cancelled orders by payment method (% of all orders)")
    ax.set_ylabel("% of orders")
    tidy_axis(ax)
    save(fig, "cancel_rate_by_payment.png")


def chart_channel_retention(channel_retention):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    palette = {"referral": BLUE, "organic": ORANGE, "social": AQUA, "ads": YELLOW}
    markers = {"referral": "o", "organic": "s", "social": "^", "ads": "D"}
    for channel, group in channel_retention.groupby("channel"):
        group = group[group["month_index"] >= 1]
        ax.plot(group["month_index"], group["retention_rate"] * 100, color=palette[channel],
                marker=markers[channel], markersize=4, linewidth=2, label=channel)
    ax.set_title("Share of customers who bought again, by acquisition channel")
    ax.set_xlabel("months after first order")
    ax.set_ylabel("% of customers active")
    ax.set_xlim(1, 12.3)
    ax.legend(frameon=False, ncol=4, loc="upper right")
    tidy_axis(ax)
    save(fig, "channel_retention.png")


def chart_cohort_heatmap(cohort):
    grid = cohort.pivot(index="cohort_month", columns="month_index", values="retention_rate")
    grid = grid.loc[:, [c for c in grid.columns if 1 <= c <= 12]].dropna(how="all")
    fig, ax = plt.subplots(figsize=(10, 7))
    image = ax.imshow(grid.to_numpy() * 100, cmap="Blues", vmin=0, vmax=40, aspect="auto")
    ax.set_xticks(range(grid.shape[1]), [str(c) for c in grid.columns])
    ax.set_yticks(range(grid.shape[0]), [str(m)[:7] for m in grid.index])
    for row in range(grid.shape[0]):
        for col in range(grid.shape[1]):
            value = grid.iat[row, col]
            if pd.notna(value):
                ax.text(col, row, f"{value * 100:.0f}", ha="center", va="center", fontsize=7,
                        color="white" if value * 100 > 24 else INK)
    ax.set_title("Cohort retention (% of the cohort active in month k, month 0 = 100%)")
    ax.set_xlabel("months after first order")
    ax.set_ylabel("cohort (month of first completed order)")
    ax.spines[:].set_visible(False)
    fig.colorbar(image, ax=ax, shrink=0.6, label="% active (scale capped at 40)")
    save(fig, "cohort_heatmap.png")


def chart_rfm(segments):
    ordered = segments.sort_values("revenue_share")
    positions = np.arange(len(ordered))
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.barh(positions + 0.2, ordered["customer_share"] * 100, height=0.38, color=GREY,
            label="share of customers")
    ax.barh(positions - 0.2, ordered["revenue_share"] * 100, height=0.38, color=BLUE,
            label="share of net revenue")
    ax.set_yticks(positions, ordered["segment"])
    for position, (c_share, r_share) in enumerate(zip(ordered["customer_share"],
                                                       ordered["revenue_share"])):
        ax.text(c_share * 100 + 0.6, position + 0.2, f"{c_share * 100:.1f}", va="center", fontsize=8)
        ax.text(r_share * 100 + 0.6, position - 0.2, f"{r_share * 100:.1f}", va="center", fontsize=8)
    ax.set_title("RFM segments: customers vs revenue (%)")
    ax.legend(frameon=False, loc="lower right")
    tidy_axis(ax, "x")
    save(fig, "rfm_segments.png")


def chart_ab_test(summary):
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    diff, low, high = (summary[k] * 100 for k in ("difference", "ci_low", "ci_high"))
    ax.axvline(0, color=INK_SOFT, linewidth=1)
    ax.plot([low, high], [0, 0], color=BLUE, linewidth=3)
    ax.plot([diff], [0], "o", color=BLUE, markersize=9, markeredgecolor="white")
    ax.text(diff, 0.12, f"{diff:+.2f} pp", ha="center", fontsize=9)
    ax.text(low, -0.16, f"{low:+.2f}", ha="center", fontsize=8, color=INK_SOFT)
    ax.text(high, -0.16, f"{high:+.2f}", ha="center", fontsize=8, color=INK_SOFT)
    ax.set_ylim(-0.4, 0.4)
    ax.set_yticks([])
    ax.set_title("Treatment minus control: 14 day conversion (percentage points, 95% CI)")
    ax.set_xlabel("percentage points")
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
    save(fig, "ab_test_difference.png")


# ---------- text ----------

def checks_against_ground_truth(monthly, category, payment, channel_retention, summary):
    results = []

    monthly = monthly.assign(order_month=pd.to_datetime(monthly["order_month"]))
    seasonal_ok = True
    for year in sorted(monthly["order_month"].dt.year.unique()):
        this_year = monthly[monthly["order_month"].dt.year == year]
        rest = this_year[this_year["order_month"].dt.month <= 10]["orders_per_active_customer"]
        late = this_year[this_year["order_month"].dt.month >= 11]["orders_per_active_customer"]
        if len(late) == 2:
            seasonal_ok &= bool((late > rest.median()).all())
    results.append(("1", "Orders per active customer higher in Nov and Dec than the median of Jan-Oct",
                    seasonal_ok))

    at_6 = channel_retention[channel_retention["month_index"] == 6].set_index("channel")["retention_rate"]
    results.append(("2", "Month 6 retention: ads lowest, referral highest",
                    at_6.idxmin() == "ads" and at_6.idxmax() == "referral"))

    results.append(("3", "Cash on delivery has the highest cancel rate",
                    payment.sort_values("cancel_rate").iloc[-1]["payment_method"] == "cod"))

    by_margin = category.sort_values("gross_margin")
    by_revenue = category.sort_values("net_revenue_vnd")
    results.append(("4", "Electronics: top revenue and lowest margin; Beauty: highest margin",
                    by_revenue.iloc[-1]["category"] == "Electronics"
                    and by_margin.iloc[0]["category"] == "Electronics"
                    and by_margin.iloc[-1]["category"] == "Beauty"))

    results.append(("5", "Treatment converts better and the 95% CI excludes 0",
                    summary["difference"] > 0 and summary["ci_low"] > 0))
    return results


def describe_seasonality(monthly):
    """Say what the data shows about Nov/Dec, instead of assuming it."""
    dates = pd.to_datetime(monthly["order_month"])
    in_top_three = []
    for year in sorted(dates.dt.year.unique()):
        this_year = monthly[dates.dt.year == year].assign(month=dates[dates.dt.year == year].dt.month)
        top_three = this_year.nlargest(3, "orders_per_active_customer")["month"].tolist()
        in_top_three.append(11 in top_three and 12 in top_three)
    if all(in_top_three):
        return "November and December are both among the 3 highest months in each year."
    return "There is no consistent November / December peak in orders per active customer."


def write_insights(tables):
    monthly, category, channel = (tables[k] for k in ("monthly", "category", "channel"))
    payment, channel_ret = tables["payment"], tables["channel_ret"]
    segments, summary, exclusions = tables["segments"], tables["ab_summary"], tables["ab_exclusions"]

    first, last = monthly.iloc[0], monthly.iloc[-1]
    total_revenue = monthly["net_revenue_vnd"].sum()
    total_orders = int(monthly["completed_orders"].sum())
    seasonal_text = describe_seasonality(monthly)
    sale_months = monthly[pd.to_datetime(monthly["order_month"]).dt.month.isin([6, 9, 11, 12])]
    other_months = monthly.drop(sale_months.index)
    year_2024 = monthly[monthly["order_month"].astype(str).str.startswith("2024")]["net_revenue_vnd"].sum()
    year_2025 = monthly[monthly["order_month"].astype(str).str.startswith("2025")]["net_revenue_vnd"].sum()

    top_cat = category.iloc[0]
    low_margin = category.sort_values("gross_margin").iloc[0]
    high_margin = category.sort_values("gross_margin").iloc[-1]

    at_6 = channel_ret[channel_ret["month_index"] == 6].set_index("channel")["retention_rate"]
    at_12 = channel_ret[channel_ret["month_index"] == 12].set_index("channel")["retention_rate"]
    channel_by_revenue = channel.set_index("channel")

    cod = payment.set_index("payment_method").loc["cod"]
    others = payment[payment["payment_method"] != "cod"]
    other_cancel_rate = others["cancelled_orders"].sum() / others["orders"].sum()

    seg = segments.set_index("segment")
    champions = seg.loc["Champions"]
    hibernating = seg.loc["Hibernating"]

    needed = int(summary["users_needed_per_group_for_1_5pp"])
    smallest_group = int(min(summary["users_control"], summary["users_treatment"]))

    lines = [
        "# Insights",
        "",
        "_Generated by `src/make_report.py` from `reports/tables/`. The data is simulated (see README), "
        "so these are findings about a simulated shop, not about a real business._",
        "",
        f"Scope: {first['order_month'][:7]} to {last['order_month'][:7]}, "
        f"{total_orders:,} completed orders, {money_bn(total_revenue)} net revenue.",
        "",
        "## BQ01. How does revenue change over time?",
        "",
        f"- Net revenue was {money_bn(year_2024)} in 2024 and {money_bn(year_2025)} in 2025 "
        f"({(year_2025 / year_2024 - 1) * 100:+.0f}%).",
        f"- Monthly revenue grew from {money_bn(first['net_revenue_vnd'])} to "
        f"{money_bn(last['net_revenue_vnd'])}. Most of this growth comes from more customers "
        f"(active customers: {int(first['active_customers']):,} -> {int(last['active_customers']):,}), "
        "not from bigger baskets: AOV stays between "
        f"{monthly['aov_vnd'].min() / 1e6:.2f}m and {monthly['aov_vnd'].max() / 1e6:.2f}m VND.",
        "- Growth hides the seasonal effect in total revenue, so the second chart uses orders per "
        f"active customer. {seasonal_text}",
        f"- In the sale months (Jun, Sep, Nov, Dec) the average discount is "
        f"{percent(sale_months['discount_rate'].mean())} of gross revenue and gross margin is "
        f"{percent(sale_months['gross_margin'].mean())}. In the other months the discount is "
        f"{percent(other_months['discount_rate'].mean())} and the margin is "
        f"{percent(other_months['gross_margin'].mean())}.",
        "",
        "![Monthly trend](../docs/images/monthly_trend.png)",
        "",
        "## BQ02. Which category brings the most revenue, and how much of it is profit?",
        "",
        f"- {top_cat['category']} is {percent(top_cat['revenue_share'])} of net revenue but its gross margin is "
        f"only {percent(top_cat['gross_margin'])}.",
        f"- {high_margin['category']} is {percent(high_margin['revenue_share'])} of revenue with the highest "
        f"margin ({percent(high_margin['gross_margin'])}).",
        f"- {low_margin['category']} has the lowest margin of all categories. A discount on it removes "
        "a large part of the profit.",
        "",
        "![Category](../docs/images/category_revenue_margin.png)",
        "",
        "## BQ03. Which channel brings loyal customers?",
        "",
        f"- Month 6 retention: {ranked_text(at_6, percent)}.",
        f"- Month 12 retention: {ranked_text(at_12, percent)} (fewer customers are old enough to be counted, "
        "so later months are noisier).",
        "- Revenue per buyer: "
        + ranked_text(channel_by_revenue["revenue_per_buyer_vnd"], lambda v: f"{v / 1e6:.2f}m VND") + ".",
        "- The share of signups that buy at least once is about the same for all channels "
        f"({percent(channel['buyer_rate'].min())} to {percent(channel['buyer_rate'].max())}). "
        "The difference between channels is what happens after the first order.",
        "",
        "![Channel retention](../docs/images/channel_retention.png)",
        "![Cohort heatmap](../docs/images/cohort_heatmap.png)",
        "",
        "## BQ04. Which customer segments are valuable?",
        "",
        f"- Champions are {percent(champions['customer_share'])} of buyers and bring "
        f"{percent(champions['revenue_share'])} of net revenue.",
        f"- Hibernating customers are {percent(hibernating['customer_share'])} of buyers "
        f"(average {hibernating['avg_recency_days']:.0f} days since last order) and still hold "
        f"{percent(hibernating['revenue_share'])} of the lifetime revenue. They are the pool for a win-back campaign.",
        f"- 'At risk' customers ({percent(seg.loc['At risk']['customer_share'])} of buyers) bought "
        f"{seg.loc['At risk']['avg_frequency']:.1f} times on average but have not ordered for "
        f"{seg.loc['At risk']['avg_recency_days']:.0f} days.",
        "",
        "![RFM](../docs/images/rfm_segments.png)",
        "",
        "## BQ05. Which payment method has a high cancel rate?",
        "",
        f"- Cash on delivery: {percent(cod['cancel_rate'])} of orders cancelled, "
        f"against {percent(other_cancel_rate)} for card and e-wallet together.",
        f"- COD is also the biggest payment method ({int(cod['orders']):,} of "
        f"{int(payment['orders'].sum()):,} orders).",
        "",
        "![Cancel rate](../docs/images/cancel_rate_by_payment.png)",
        "",
        "## BQ06. Did the email campaign improve conversion?",
        "",
        "Checks before the test:",
        "",
        markdown_table(exclusions),
        "",
        f"- Split: {int(summary['users_control']):,} control / {int(summary['users_treatment']):,} treatment, "
        f"sample ratio check p = {summary['srm_p_value']:.2f} "
        + ("(no sign of a broken split)." if summary["srm_p_value"] >= 0.01
           else "(the split looks broken, do not trust the result)."),
        "",
        "Result:",
        "",
        f"- 14 day conversion: control {percent(summary['control_rate'], 2)}, "
        f"treatment {percent(summary['treatment_rate'], 2)} "
        f"(difference {summary['difference'] * 100:+.2f} pp, relative lift {summary['relative_lift'] * 100:+.1f}%).",
        f"- 95% CI for the difference: {summary['ci_low'] * 100:+.2f} to {summary['ci_high'] * 100:+.2f} pp, "
        f"z = {summary['z']:.2f}, p = {summary['p_value']:.3f}.",
        f"- Revenue per user: control {summary['control_revenue_per_user']:,.0f} VND, treatment "
        f"{summary['treatment_revenue_per_user']:,.0f} VND, Welch t-test p = {summary['revenue_p_value']:.2f}.",
        "",
        "How to read it:",
        "",
        ("- The conversion difference is statistically significant at 5%, but the interval is wide: "
         "the true lift could be small."
         if summary["ci_low"] > 0 else
         "- The conversion difference is not statistically significant at 5%."),
        ("- The revenue per user difference is NOT statistically significant, so there is no evidence yet "
         "that the campaign brings more money per user."
         if summary["revenue_p_value"] >= 0.05 else
         "- The revenue per user difference is also statistically significant."),
        f"- To detect a 1.5 pp lift with 80% power the test needs about {needed:,} users per group; "
        f"the smallest group has {smallest_group:,}"
        + (", so the test is underpowered for that effect size." if smallest_group < needed
           else ", so the sample is large enough for that effect size."),
        "",
        "![A/B test](../docs/images/ab_test_difference.png)",
        "",
        "## Check against the planted patterns",
        "",
        "Compares the results with `docs/ground_truth.md`. This section only reports; "
        "it never changes any query.",
        "",
        "| # | Planted pattern | Result |",
        "|---|-----------------|--------|",
    ]
    for number, text, ok in checks_against_ground_truth(monthly, category, payment, channel_ret, summary):
        lines.append(f"| {number} | {text} | {'found' if ok else 'NOT FOUND'} |")
    lines.append("")
    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main():
    tables = {
        "monthly": read_table("rpt_monthly_kpis"),
        "category": read_table("rpt_category_kpis"),
        "channel": read_table("rpt_channel_kpis"),
        "city": read_table("rpt_city_kpis"),
        "payment": read_table("rpt_payment_status"),
        "cohort": read_table("rpt_cohort_retention"),
        "channel_ret": read_table("rpt_channel_retention"),
        "segments": read_table("rpt_rfm_segments"),
        "ab_exclusions": read_table("ab_test_exclusions"),
        "ab_summary": json.loads((TABLES_DIR / "ab_test_summary.json").read_text(encoding="utf-8")),
    }
    chart_monthly_trend(tables["monthly"])
    chart_category(tables["category"])
    chart_payment(tables["payment"])
    chart_channel_retention(tables["channel_ret"])
    chart_cohort_heatmap(tables["cohort"])
    chart_rfm(tables["segments"])
    chart_ab_test(tables["ab_summary"])
    write_insights(tables)
    print(f"wrote {REPORT_PATH} and charts in {IMAGES_DIR}")


if __name__ == "__main__":
    main()
