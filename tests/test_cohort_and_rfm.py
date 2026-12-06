from conftest import scalar


def test_month_zero_retention_is_100_percent(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) FROM rpt_cohort_retention "
                             "WHERE month_index = 0 AND retention_rate <> 1") == 0
    assert scalar(warehouse, "SELECT COUNT(*) FROM rpt_channel_retention "
                             "WHERE month_index = 0 AND retention_rate <> 1") == 0


def test_retention_is_a_valid_share(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) FROM rpt_cohort_retention "
                             "WHERE retention_rate < 0 OR retention_rate > 1") == 0
    assert scalar(warehouse, "SELECT COUNT(*) FROM rpt_channel_retention "
                             "WHERE retention_rate < 0 OR retention_rate > 1") == 0


def test_cohort_sizes_add_up_to_buyers(warehouse):
    from_cohorts = scalar(warehouse, "SELECT SUM(cohort_size) FROM rpt_cohort_retention "
                                     "WHERE month_index = 0")
    buyers = scalar(warehouse, "SELECT COUNT(first_order_date) FROM dim_customers")
    assert from_cohorts == buyers


def test_no_cohort_cell_is_in_the_future(warehouse):
    last_month = scalar(warehouse, "SELECT MAX(order_month) FROM fct_orders")
    cells_after_data = scalar(
        warehouse,
        f"SELECT COUNT(*) FROM rpt_cohort_retention "
        f"WHERE CAST(cohort_month + TO_MONTHS(CAST(month_index AS INTEGER)) AS DATE) > DATE '{last_month}'")
    assert cells_after_data == 0


def test_every_buyer_has_exactly_one_rfm_row(warehouse):
    buyers = scalar(warehouse, "SELECT COUNT(*) FROM dim_customers WHERE completed_orders > 0")
    rows = scalar(warehouse, "SELECT COUNT(*) FROM rpt_rfm_customers")
    distinct = scalar(warehouse, "SELECT COUNT(DISTINCT customer_id) FROM rpt_rfm_customers")
    assert rows == distinct == buyers


def test_rfm_scores_are_between_1_and_5(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) FROM rpt_rfm_customers WHERE "
                             "r_score NOT BETWEEN 1 AND 5 OR f_score NOT BETWEEN 1 AND 5 "
                             "OR m_score NOT BETWEEN 1 AND 5") == 0


def test_rfm_direction_of_scores(warehouse):
    # recent buyers must score higher on recency than old ones
    best = scalar(warehouse, "SELECT AVG(recency_days) FROM rpt_rfm_customers WHERE r_score = 5")
    worst = scalar(warehouse, "SELECT AVG(recency_days) FROM rpt_rfm_customers WHERE r_score = 1")
    assert best < worst


def test_rfm_segments_cover_everyone_and_all_revenue(warehouse):
    assert scalar(warehouse, "SELECT COUNT(*) FROM rpt_rfm_customers WHERE segment IS NULL") == 0
    assert scalar(warehouse, "SELECT SUM(customers) FROM rpt_rfm_segments") == \
        scalar(warehouse, "SELECT COUNT(*) FROM rpt_rfm_customers")
    assert scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM rpt_rfm_segments") == \
        scalar(warehouse, "SELECT SUM(net_revenue_vnd) FROM rpt_monthly_kpis")


def test_recency_is_at_least_one_day(warehouse):
    # the snapshot date is the day AFTER the last completed order
    assert scalar(warehouse, "SELECT MIN(recency_days) FROM rpt_rfm_customers") == 1
