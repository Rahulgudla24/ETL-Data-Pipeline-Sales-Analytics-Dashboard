"""Load: write orders_cleaned.csv into MySQL (safe to re-run)."""

import logging

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from config import PROCESSED_FILE, SCHEMA_FILE, TABLE_NAME, setup_logging
from db import get_engine

log = logging.getLogger("load")


def read_processed() -> pd.DataFrame:
    if not PROCESSED_FILE.exists():
        raise FileNotFoundError(
            f"{PROCESSED_FILE} not found. Run transform.py first."
        )

    df = pd.read_csv(
        PROCESSED_FILE,
        dtype={"postal_code": str},           # keep '05401' and 'M3C' intact
        parse_dates=["order_date", "ship_date"],
    )
    df["order_date"] = df["order_date"].dt.date
    df["ship_date"] = df["ship_date"].dt.date
    df["postal_code"] = df["postal_code"].astype(object).where(
        df["postal_code"].notna(), None
    )
    log.info("Read %d rows, %d columns from %s", len(df), df.shape[1], PROCESSED_FILE)
    return df


def ensure_schema(engine: Engine) -> None:
    """Run sql/schema.sql (CREATE TABLE IF NOT EXISTS + views)."""
    script = SCHEMA_FILE.read_text(encoding="utf-8")
    statements = [s.strip() for s in script.split(";") if s.strip()]
    with engine.begin() as connection:
        for statement in statements:
            # skip chunks that are only comments
            body = "\n".join(
                line for line in statement.splitlines()
                if not line.strip().startswith("--")
            ).strip()
            if body:
                connection.execute(text(body))
    log.info("Schema ensured")


def load(df: pd.DataFrame, engine: Engine) -> int:
    """Replace table contents inside ONE transaction.

    If the insert fails, the DELETE is rolled back, so the table is never left
    empty or half-loaded. Re-running never duplicates rows.
    """
    with engine.begin() as connection:
        connection.execute(text(f"DELETE FROM {TABLE_NAME}"))
        df.to_sql(
            name=TABLE_NAME,
            con=connection,
            if_exists="append",
            index=False,
            chunksize=500,
            method="multi",
        )
        total = connection.execute(text(f"SELECT COUNT(*) FROM {TABLE_NAME}")).scalar()

    if total != len(df):
        raise RuntimeError(f"Row count mismatch: loaded {len(df)}, table has {total}")
    return total


def main() -> None:
    df = read_processed()
    engine = get_engine()
    log.info("MySQL connection successful")
    ensure_schema(engine)
    total = load(df, engine)
    log.info("ETL LOAD COMPLETED | table=%s rows_loaded=%d rows_in_db=%d",
             TABLE_NAME, len(df), total)


if __name__ == "__main__":
    setup_logging()
    main()
