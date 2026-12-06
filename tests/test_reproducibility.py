"""Same seed -> same data -> same results. This is what makes the README numbers checkable."""
import pandas as pd
from conftest import scalar  # noqa: F401  (kept so pytest rootdir imports stay consistent)

import build_warehouse
import generate_data


def test_same_seed_gives_identical_tables(small_tables):
    again = generate_data.build_all_tables(seed=7, n_customers=1500, n_ab_users=3000)
    for name, frame in small_tables.items():
        pd.testing.assert_frame_equal(frame, again[name])


def test_different_seed_gives_different_data(small_tables):
    other = generate_data.build_all_tables(seed=8, n_customers=1500, n_ab_users=3000)
    assert not small_tables["orders"].equals(other["orders"])


def test_running_the_pipeline_twice_gives_the_same_result(tmp_path, small_tables):
    generate_data.write_tables(small_tables, tmp_path / "raw")
    db_path = tmp_path / "warehouse.duckdb"
    totals = []
    for _ in range(2):
        build_warehouse.build(raw_dir=tmp_path / "raw", db_path=db_path, export_dir=None)
        import duckdb
        connection = duckdb.connect(str(db_path), read_only=True)
        totals.append(connection.execute(
            "SELECT SUM(net_revenue_vnd), COUNT(*) FROM fct_orders").fetchone())
        connection.close()
    assert totals[0] == totals[1]
