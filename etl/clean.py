"""Cleaning rules. Each function takes a raw table and returns a clean one.

Nothing here touches the database, which makes the rules easy to test.
"""
import pandas as pd


def _city(col: pd.Series) -> pd.Series:
    return col.str.strip().str.lower()


def clean_customers(raw: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "customer_id": raw["customer_id"],
        "customer_unique_id": raw["customer_unique_id"],
        "zip_prefix": raw["customer_zip_code_prefix"].str.zfill(5),
        "city": _city(raw["customer_city"]),
        "state": raw["customer_state"].str.strip().str.upper(),
    }).drop_duplicates("customer_id")


def clean_sellers(raw: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "seller_id": raw["seller_id"],
        "zip_prefix": raw["seller_zip_code_prefix"].str.zfill(5),
        "city": _city(raw["seller_city"]),
        "state": raw["seller_state"].str.strip().str.upper(),
    }).drop_duplicates("seller_id")


def clean_products(raw: pd.DataFrame, translation: pd.DataFrame) -> pd.DataFrame:
    english = translation.set_index("product_category_name")[
        "product_category_name_english"
    ]
    original = raw["product_category_name"]
    out = pd.DataFrame({
        "product_id": raw["product_id"],
        # English name, else the Portuguese one, else "unknown"
        "category": original.map(english).fillna(original).fillna("unknown"),
    })
    for source, target in {
        "product_weight_g": "weight_g",
        "product_length_cm": "length_cm",
        "product_height_cm": "height_cm",
        "product_width_cm": "width_cm",
    }.items():
        values = pd.to_numeric(raw[source])
        # A product can't weigh 0 g, so treat 0 as missing
        out[target] = values.where(values > 0).astype("Int64")
    return out.drop_duplicates("product_id")


def clean_orders(raw: pd.DataFrame) -> pd.DataFrame:
    def when(column: str) -> pd.Series:
        return pd.to_datetime(raw[column], format="%Y-%m-%d %H:%M:%S")

    return pd.DataFrame({
        "order_id": raw["order_id"],
        "customer_id": raw["customer_id"],
        "status": raw["order_status"].str.strip().str.lower(),
        "purchased_at": when("order_purchase_timestamp"),
        "approved_at": when("order_approved_at"),
        "shipped_at": when("order_delivered_carrier_date"),
        "delivered_at": when("order_delivered_customer_date"),
        "estimated_delivery_date": when("order_estimated_delivery_date").dt.date,
    }).drop_duplicates("order_id")


def clean_order_items(raw: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "order_id": raw["order_id"],
        "item_number": raw["order_item_id"].astype(int),
        "product_id": raw["product_id"],
        "seller_id": raw["seller_id"],
        "price": pd.to_numeric(raw["price"]),
        "freight_value": pd.to_numeric(raw["freight_value"]),
    }).drop_duplicates(["order_id", "item_number"])
