"""Reconciliation: the same number must come out of every table that can produce it."""
from conftest import scalar


def test_order_revenue_equals_line_revenue(warehouse):
    # grain check: orders are summed from lines, so nothing is counted twice
    by_orders = scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM fct_orders")
    by_lines = scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM fct_order_lines")
    assert by_orders == by_lines


def test_joining_lines_onto_orders_would_double_count(warehouse):
    # this is the mistake the grain rule prevents: it must give a LARGER (wrong) number
    wrong = scalar(warehouse, "SELECT SUM(o.net_revenue_vnd) FROM fct_orders o "
                              "JOIN fct_order_lines l USING (order_id)")
    right = scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM fct_orders")
    assert wrong > right


def test_one_row_per_order_and_per_customer(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM fct_orders") == 0
    assert scalar(warehouse, "SELECT COUNT(*) - COUNT(DISTINCT customer_id) FROM dim_customers") == 0


def test_discount_and_cogs_arithmetic(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) FROM fct_order_lines "
                             "WHERE net_revenue_vnd <> gross_revenue_vnd - discount_vnd") == 0
    assert scalar(warehouse, "SELECT COUNT(*) FROM fct_orders "
                             "WHERE gross_profit_vnd <> net_revenue_vnd - cogs_vnd") == 0


def test_monthly_kpi_matches_completed_orders(warehouse):
    from_kpi = scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM rpt_monthly_kpis")
    from_orders = scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM fct_orders "
                                    "WHERE status = 'completed'")
    assert from_kpi == from_orders


def test_category_and_channel_kpis_match_monthly(warehouse):
    total = scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM rpt_monthly_kpis")
    assert scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM rpt_category_kpis") == total
    assert scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM rpt_channel_kpis") == total
    assert scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM rpt_city_kpis") == total


def test_revenue_only_counts_completed_orders(warehouse):
    all_statuses = scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM fct_orders")
    completed = scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM rpt_monthly_kpis")
    assert completed < all_statuses


def test_aov_and_margin_formulas(warehouse):
    row = warehouse.execute(
        "SELECT net_revenue_vnd, completed_orders, aov_vnd, gross_profit_vnd, gross_margin "
        "FROM rpt_monthly_kpis ORDER BY net_revenue_vnd DESC LIMIT 1").fetchone()
    revenue, orders, aov, profit, margin = row
    assert abs(aov - revenue / orders) <= 0.5
    assert abs(margin - profit / revenue) <= 0.00005


def test_cancel_rates_are_between_zero_and_one(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) FROM rpt_payment_status "
                             "WHERE cancel_rate < 0 OR cancel_rate > 1") == 0
    assert scalar(warehouse, "SELECT SUM(orders) FROM rpt_payment_status") == \
        scalar(warehouse, "SELECT COUNT(*) FROM fct_orders")
