"""A/B test analysis for the email campaign (BQ06).

Order of work:
  1. check the assignment (one user = one variant) and the observation window
  2. check the split is really 50/50 (sample ratio mismatch)
  3. compare conversion with a two-proportion z-test and a 95% confidence interval
  4. compare revenue per user with Welch's t-test
  5. check whether the sample was big enough (sample size calculation)

Usage:
    python src/ab_test.py
"""
import json
import math

import duckdb
import pandas as pd
from scipy import stats

from config import TABLES_DIR, WAREHOUSE_PATH

ALPHA = 0.05
POWER = 0.80


def two_proportion_ztest(conversions_a, users_a, conversions_b, users_b, alpha=ALPHA):
    """Compare conversion of B (treatment) against A (control), two-sided."""
    rate_a = conversions_a / users_a
    rate_b = conversions_b / users_b
    difference = rate_b - rate_a

    # test: standard error under H0 (both groups share one rate)
    pooled = (conversions_a + conversions_b) / (users_a + users_b)
    se_test = math.sqrt(pooled * (1 - pooled) * (1 / users_a + 1 / users_b))
    z_value = difference / se_test
    p_value = 2 * (1 - stats.norm.cdf(abs(z_value)))

    # interval: standard error without assuming H0
    se_interval = math.sqrt(rate_a * (1 - rate_a) / users_a + rate_b * (1 - rate_b) / users_b)
    z_crit = stats.norm.ppf(1 - alpha / 2)
    return {
        "control_rate": rate_a,
        "treatment_rate": rate_b,
        "difference": difference,
        "ci_low": difference - z_crit * se_interval,
        "ci_high": difference + z_crit * se_interval,
        "relative_lift": difference / rate_a,
        "z": z_value,
        "p_value": p_value,
    }


def sample_ratio_check(users_control, users_treatment, expected_share_control=0.5):
    """Chi-square test: is the real split different from the planned one?

    A tiny p-value means the assignment is broken, and the A/B result cannot be trusted.
    """
    total = users_control + users_treatment
    expected = [total * expected_share_control, total * (1 - expected_share_control)]
    statistic, p_value = stats.chisquare([users_control, users_treatment], f_exp=expected)
    return {"chi2": statistic, "p_value": p_value}


def users_needed_per_group(baseline_rate, min_difference, alpha=ALPHA, power=POWER):
    """Users per group to detect `min_difference` (absolute) with a two-sided z-test."""
    rate_b = baseline_rate + min_difference
    z_alpha = stats.norm.ppf(1 - alpha / 2)
    z_power = stats.norm.ppf(power)
    variance = baseline_rate * (1 - baseline_rate) + rate_b * (1 - rate_b)
    return math.ceil((z_alpha + z_power) ** 2 * variance / min_difference ** 2)


def load_users(db_path):
    connection = duckdb.connect(str(db_path), read_only=True)
    try:
        return connection.execute("SELECT * FROM stg_ab_test").df()
    finally:
        connection.close()


def filter_users(users):
    """Return (clean users, table that shows how many users each rule removed)."""
    unique_users = users["user_id"].nunique()

    not_contaminated = users[~users["is_in_both_variants"]]
    complete = not_contaminated[not_contaminated["has_full_window"]]

    exclusions = pd.DataFrame({
        "step": ["unique users in the export (after removing exact duplicate rows)",
                 "after removing users assigned to both variants",
                 "after removing users without a full 14 day window"],
        "users_left": [unique_users, not_contaminated["user_id"].nunique(),
                       complete["user_id"].nunique()],
    })
    exclusions["removed_by_step"] = (-exclusions["users_left"].diff()).fillna(0).astype(int)
    return complete, exclusions


def analyse(users):
    control = users[users["variant"] == "control"]
    treatment = users[users["variant"] == "treatment"]

    split = sample_ratio_check(len(control), len(treatment))
    conversion = two_proportion_ztest(
        int(control["converted_14d"].sum()), len(control),
        int(treatment["converted_14d"].sum()), len(treatment))

    # revenue per user counts users who did not buy as 0. Revenue is skewed, so Welch (no equal
    # variance assumption) is the safer default.
    t_result = stats.ttest_ind(treatment["revenue_14d_vnd"], control["revenue_14d_vnd"],
                               equal_var=False)
    revenue = {
        "control_revenue_per_user": float(control["revenue_14d_vnd"].mean()),
        "treatment_revenue_per_user": float(treatment["revenue_14d_vnd"].mean()),
        "revenue_t": float(t_result.statistic),
        "revenue_p_value": float(t_result.pvalue),
    }

    needed = users_needed_per_group(conversion["control_rate"], 0.015)
    return {
        "users_control": len(control),
        "users_treatment": len(treatment),
        "srm_chi2": float(split["chi2"]),
        "srm_p_value": float(split["p_value"]),
        **{key: float(value) for key, value in conversion.items()},
        **revenue,
        "users_needed_per_group_for_1_5pp": needed,
    }


def main():
    users = load_users(WAREHOUSE_PATH)
    clean, exclusions = filter_users(users)
    result = analyse(clean)

    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    exclusions.to_csv(TABLES_DIR / "ab_test_exclusions.csv", index=False)
    (TABLES_DIR / "ab_test_summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(exclusions.to_string(index=False))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
