"""Paths used by every script. Change them here, nowhere else."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_ROOT / "data" / "raw"
WAREHOUSE_PATH = PROJECT_ROOT / "data" / "warehouse.duckdb"
SQL_DIR = PROJECT_ROOT / "sql"
TABLES_DIR = PROJECT_ROOT / "reports" / "tables"
REPORT_PATH = PROJECT_ROOT / "reports" / "insights.md"
IMAGES_DIR = PROJECT_ROOT / "docs" / "images"

# Order of the raw files; build_warehouse.py loads them as raw_<name>
RAW_TABLE_NAMES = ["customers", "products", "orders", "order_items", "ab_test"]
