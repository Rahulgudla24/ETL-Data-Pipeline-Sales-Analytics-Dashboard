"""Extract: read the raw Superstore workbook."""

import logging
from pathlib import Path

import pandas as pd

from config import RAW_FILE, setup_logging

log = logging.getLogger("extract")


def extract(path: Path = RAW_FILE) -> dict[str, pd.DataFrame]:
    """Read Orders, Returns and People sheets.

    Postal Code is read as text on purpose: Canadian codes are alphanumeric
    (e.g. 'M3C') and US ZIPs can start with 0 (e.g. '05401').
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Raw file not found: {path}\n"
            "Place sample_-_superstore.xls in data/raw/."
        )

    log.info("Reading %s", path)
    sheets = {
        "orders": pd.read_excel(path, sheet_name="Orders", dtype={"Postal Code": str}),
        "returns": pd.read_excel(path, sheet_name="Returns"),
        "people": pd.read_excel(path, sheet_name="People"),
    }

    for name, df in sheets.items():
        log.info("%-8s shape=%s", name, df.shape)

    return sheets


if __name__ == "__main__":
    setup_logging()
    data = extract()
    print(data["orders"].head())
