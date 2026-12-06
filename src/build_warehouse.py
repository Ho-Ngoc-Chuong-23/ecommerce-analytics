"""Load the raw CSV files into DuckDB, run the SQL files in order, export the report tables.

Usage:
    python src/build_warehouse.py

Safe to run many times: every table is created with CREATE OR REPLACE.
"""
from pathlib import Path

import duckdb

from config import RAW_DIR, RAW_TABLE_NAMES, SQL_DIR, TABLES_DIR, WAREHOUSE_PATH


def load_raw_tables(connection, raw_dir):
    for name in RAW_TABLE_NAMES:
        csv_path = Path(raw_dir) / f"{name}.csv"
        if not csv_path.exists():
            raise FileNotFoundError(f"{csv_path} not found. Run: python src/generate_data.py")
        connection.execute(
            f"CREATE OR REPLACE TABLE raw_{name} AS "
            f"SELECT * FROM read_csv('{csv_path.as_posix()}', header = true)"
        )


def run_sql_files(connection, sql_dir):
    for sql_file in sorted(Path(sql_dir).glob("*.sql")):
        print(f"running {sql_file.name}")
        connection.execute(sql_file.read_text(encoding="utf-8"))


def export_report_tables(connection, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    names = [row[0] for row in connection.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_name LIKE 'rpt_%' "
        "ORDER BY table_name").fetchall()]
    for name in names:
        out = (folder / f"{name}.csv").as_posix()
        connection.execute(f"COPY (SELECT * FROM {name}) TO '{out}' (HEADER, DELIMITER ',')")
    print(f"exported {len(names)} tables to {folder}")


def build(raw_dir=RAW_DIR, db_path=WAREHOUSE_PATH, export_dir=TABLES_DIR):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(db_path))
    try:
        load_raw_tables(connection, raw_dir)
        run_sql_files(connection, SQL_DIR)
        if export_dir is not None:
            export_report_tables(connection, export_dir)
    finally:
        connection.close()


if __name__ == "__main__":
    build()
