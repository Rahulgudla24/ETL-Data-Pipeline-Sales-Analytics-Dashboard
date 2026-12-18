"""Single place that reads .env and builds the SQLAlchemy engine."""

import os
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from config import ENV_FILE

REQUIRED_VARIABLES = ["DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_NAME"]


def get_engine() -> Engine:
    """Return a MySQL engine, or raise ValueError if .env is incomplete."""
    load_dotenv(ENV_FILE)

    values = {name: os.getenv(name) for name in REQUIRED_VARIABLES}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise ValueError(
            f"Missing environment variables: {', '.join(missing)} "
            f"(looked for {ENV_FILE})"
        )

    url = (
        f"mysql+pymysql://{values['DB_USER']}:{quote_plus(values['DB_PASSWORD'])}"
        f"@{values['DB_HOST']}:{values['DB_PORT']}/{values['DB_NAME']}"
    )
    engine = create_engine(url, pool_pre_ping=True)

    with engine.connect() as connection:  # fail fast if the DB is unreachable
        connection.execute(text("SELECT 1"))

    return engine
