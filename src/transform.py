"""Transform: clean the Orders sheet and write data/processed/orders_cleaned.csv."""

import logging

import pandas as pd

from config import PROCESSED_FILE, setup_logging
from extract import extract

log = logging.getLogger("transform")

MONEY_COLUMNS = ["sales", "profit"]
KEY_COLUMNS = [
    "row_id", "order_id", "order_date", "ship_date", "customer_id",
    "product_id", "sales", "quantity", "discount", "profit",
]


def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace("/", "_", regex=False)
        .str.replace("-", "_", regex=False)   # Sub-Category -> sub_category
        .str.replace(" ", "_", regex=False)
    )
    return df


def clean_postal_code(series: pd.Series) -> pd.Series:
    """Keep postal codes as text. Restore leading zeros on numeric US ZIPs."""
    s = series.astype("string").str.strip()
    s = s.str.replace(r"\.0$", "", regex=True)
    is_numeric = s.str.fullmatch(r"\d+").fillna(False)
    s = s.where(~is_numeric, s.str.zfill(5))
    return s.astype(object).where(s.notna(), None)


def transform(orders: pd.DataFrame, returns: pd.DataFrame) -> pd.DataFrame:
    df = clean_column_names(orders)

    # Dates are already datetimes when read via pandas; coerce defensively.
    for col in ["order_date", "ship_date"]:
        df[col] = pd.to_datetime(df[col], errors="coerce").dt.normalize()

    # Proper integer / text types (no more 1.0, 2.0, 77095.0)
    df["row_id"] = df["row_id"].astype("int64")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="raise").astype("int64")
    df["postal_code"] = clean_postal_code(df["postal_code"])

    # Money / ratio columns: numeric and free of float noise
    for col in MONEY_COLUMNS + ["discount"]:
        df[col] = pd.to_numeric(df[col], errors="raise")
    df[MONEY_COLUMNS] = df[MONEY_COLUMNS].round(4)
    df["discount"] = df["discount"].round(2)

    df["shipping_days"] = (df["ship_date"] - df["order_date"]).dt.days

    # Returned orders flag (Returns sheet lists returned Order IDs)
    returned_ids = set(
        returns.loc[returns["Returned"].astype(str).str.lower() == "yes", "Order ID"]
    )
    df["is_returned"] = df["order_id"].isin(returned_ids).astype("int64")

    return df


def validate(df: pd.DataFrame) -> None:
    """Raise ValueError if the data breaks a rule, so bad data never reaches MySQL."""
    problems = []

    null_counts = df[KEY_COLUMNS].isna().sum()
    for col, n in null_counts[null_counts > 0].items():
        problems.append(f"{n} null values in key column '{col}'")

    checks = {
        "negative sales": (df["sales"] < 0).sum(),
        "quantity <= 0": (df["quantity"] <= 0).sum(),
        "discount outside 0-1": ((df["discount"] < 0) | (df["discount"] > 1)).sum(),
        "ship date before order date": (df["shipping_days"] < 0).sum(),
        "duplicate row_id": df["row_id"].duplicated().sum(),
        "fully duplicated rows": df.duplicated().sum(),
    }
    for name, count in checks.items():
        if count:
            problems.append(f"{count} rows with {name}")

    if problems:
        raise ValueError("Data validation failed:\n - " + "\n - ".join(problems))

    log.info("All validation checks passed")
    # Informational only: nullable by design
    log.info("Null postal codes: %d", df["postal_code"].isna().sum())


def main() -> pd.DataFrame:
    data = extract()
    df = transform(data["orders"], data["returns"])
    validate(df)

    PROCESSED_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED_FILE, index=False)
    log.info("Saved %s rows x %s cols -> %s", len(df), df.shape[1], PROCESSED_FILE)
    return df


if __name__ == "__main__":
    setup_logging()
    main()
