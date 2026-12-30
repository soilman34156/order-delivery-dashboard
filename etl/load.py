"""Load the Olist CSV files into PostgreSQL.

Run from the project folder:  python -m etl.load
Safe to run again: each run replaces the data instead of adding to it.
"""
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import OperationalError

from etl import clean

ROOT = Path(__file__).resolve().parent.parent
FILES = {
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "translation": "product_category_name_translation.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
}


def read_raw(data_dir: Path) -> dict[str, pd.DataFrame]:
    missing = [name for name in FILES.values() if not (data_dir / name).exists()]
    if missing:
        raise FileNotFoundError(f"Not found in {data_dir}: {', '.join(missing)}")
    # Read as text so zip codes keep their leading zeros.
    # utf-8-sig drops the invisible marker at the start of one of the files.
    return {
        key: pd.read_csv(data_dir / name, dtype=str, encoding="utf-8-sig")
        for key, name in FILES.items()
    }


def clean_all(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    # Order matters: a table must come after the tables it points to.
    return {
        "customers": clean.clean_customers(raw["customers"]),
        "sellers": clean.clean_sellers(raw["sellers"]),
        "products": clean.clean_products(raw["products"], raw["translation"]),
        "orders": clean.clean_orders(raw["orders"]),
        "order_items": clean.clean_order_items(raw["order_items"]),
    }


def load(engine: Engine, data_dir: Path) -> dict[str, tuple[int, int]]:
    """Load everything and return {table: (rows in the CSV, rows in the database)}."""
    raw = read_raw(data_dir)
    tables = clean_all(raw)
    schema = (ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")
    counts = {}
    # One transaction: if any step fails, the old data stays as it was.
    with engine.begin() as conn:
        conn.exec_driver_sql(schema)
        conn.exec_driver_sql(f"TRUNCATE {', '.join(tables)}")
        for name, df in tables.items():
            df.to_sql(name, conn, if_exists="append", index=False, chunksize=10_000)
            loaded = conn.exec_driver_sql(f"SELECT count(*) FROM {name}").scalar_one()
            counts[name] = (len(raw[name]), loaded)
    return counts


def main() -> None:
    load_dotenv(ROOT / ".env")
    url = os.getenv("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL is not set. Copy .env.example to .env first.")
    try:
        counts = load(create_engine(url), ROOT / "data" / "raw")
    except FileNotFoundError as error:
        sys.exit(str(error))
    except OperationalError as error:
        sys.exit(f"Could not connect to the database. Is Docker running?\n{error.orig}")
    print(f"{'table':<14}{'in CSV':>10}{'loaded':>10}")
    for name, (in_csv, loaded) in counts.items():
        print(f"{name:<14}{in_csv:>10,}{loaded:>10,}")


if __name__ == "__main__":
    main()
