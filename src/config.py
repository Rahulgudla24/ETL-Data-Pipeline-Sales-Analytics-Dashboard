"""Shared paths and logging setup for the whole project."""

import logging
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_FILE = PROJECT_ROOT / "data" / "raw" / "sample_-_superstore.xls"
PROCESSED_FILE = PROJECT_ROOT / "data" / "processed" / "orders_cleaned.csv"
SCHEMA_FILE = PROJECT_ROOT / "sql" / "schema.sql"
ENV_FILE = PROJECT_ROOT / ".env"

TABLE_NAME = "fact_sales"


def setup_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
