import pytest

import ab_test


def test_ztest_matches_hand_calculation():
    # 90/1000 vs 120/1000: pooled p = 0.105, se = sqrt(0.105 * 0.895 * 2 / 1000), z = 0.03 / se
    result = ab_test.two_proportion_ztest(90, 1000, 120, 1000)
    assert result["difference"] == pytest.approx(0.03)
    assert result["z"] == pytest.approx(2.188, abs=0.01)
    assert result["p_value"] == pytest.approx(0.0287, abs=0.001)
    assert result["relative_lift"] == pytest.approx(0.3333, abs=0.001)
    assert result["ci_low"] < result["difference"] < result["ci_high"]


def test_identical_groups_give_no_effect():
    result = ab_test.two_proportion_ztest(100, 1000, 100, 1000)
    assert result["difference"] == 0
    assert result["p_value"] == pytest.approx(1.0)


def test_srm_accepts_a_fair_split_and_rejects_a_broken_one():
    assert ab_test.sample_ratio_check(5000, 5000)["p_value"] > 0.9
    assert ab_test.sample_ratio_check(5300, 4700)["p_value"] < 0.001


def test_sample_size_for_known_case():
    # by hand: (1.960 + 0.842)^2 * (0.09 * 0.91 + 0.105 * 0.895) / 0.015^2 = 6,135.4 -> 6,136
    assert ab_test.users_needed_per_group(0.09, 0.015) == pytest.approx(6136, abs=3)
    # a smaller effect needs far more users
    assert ab_test.users_needed_per_group(0.09, 0.0075) > 3 * ab_test.users_needed_per_group(0.09, 0.015)


def test_each_user_is_in_one_variant_after_filtering(warehouse):
    users = warehouse.execute("SELECT * FROM stg_ab_test").df()
    clean, _ = ab_test.filter_users(users)
    assert clean["user_id"].is_unique
    assert clean["has_full_window"].all()
    assert not clean["is_in_both_variants"].any()


def test_contaminated_users_were_present_before_filtering(warehouse):
    users = warehouse.execute("SELECT * FROM stg_ab_test").df()
    assert users["is_in_both_variants"].any()
    assert (~users["has_full_window"]).any()


def test_exclusion_table_adds_up(warehouse):
    users = warehouse.execute("SELECT * FROM stg_ab_test").df()
    clean, exclusions = ab_test.filter_users(users)
    first = exclusions["users_left"].iloc[0]
    assert first - exclusions["removed_by_step"].sum() == exclusions["users_left"].iloc[-1]
    assert exclusions["users_left"].iloc[-1] == len(clean)


def test_full_analysis_returns_sane_numbers(warehouse):
    users = warehouse.execute("SELECT * FROM stg_ab_test").df()
    clean, _ = ab_test.filter_users(users)
    result = ab_test.analyse(clean)
    assert 0 <= result["control_rate"] <= 1
    assert result["ci_low"] <= result["difference"] <= result["ci_high"]
    assert 0 <= result["p_value"] <= 1
