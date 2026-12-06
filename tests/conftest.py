"""Shared fixtures: a small dataset is generated and loaded once, then every test reads it."""
import duckdb
import pytest

import build_warehouse
import generate_data


@pytest.fixture(scope="session")
def small_tables():
    return generate_data.build_all_tables(seed=7, n_customers=1500, n_ab_users=3000)


@pytest.fixture(scope="session")
def warehouse(tmp_path_factory, small_tables):
    folder = tmp_path_factory.mktemp("shop")
    generate_data.write_tables(small_tables, folder / "raw")
    db_path = folder / "warehouse.duckdb"
    build_warehouse.build(raw_dir=folder / "raw", db_path=db_path, export_dir=None)
    connection = duckdb.connect(str(db_path), read_only=True)
    yield connection
    connection.close()


def scalar(connection, query):
    return connection.execute(query).fetchone()[0]
