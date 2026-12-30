"""Shared test setup.

Tests use their own database, whose name ends in _test, so they can never
wipe the real data. It is created automatically.
"""
import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

from etl.load import FILES, ROOT, load

# Five orders covering the cases that matter. The first two share one person.
CSV = {
    "customers": """customer_id,customer_unique_id,customer_zip_code_prefix,customer_city,customer_state
c1,person1,01001, Sao Paulo ,sp
c2,person1,01001,sao paulo,SP
c3,person2,20000,rio de janeiro,RJ
c4,person3,30000,belo horizonte,MG
c5,person4,40000,salvador,BA
c5,person4,40000,salvador,BA
""",
    "sellers": """seller_id,seller_zip_code_prefix,seller_city,seller_state
s1,04001,sao paulo,SP
""",
    "products": """product_id,product_category_name,product_weight_g,product_length_cm,product_height_cm,product_width_cm
p1,beleza_saude,500,10,10,10
p2,pc_gamer,0,20,20,20
p3,,,,,
""",
    "translation": """product_category_name,product_category_name_english
beleza_saude,health_beauty
""",
    "orders": """order_id,customer_id,order_status,order_purchase_timestamp,order_approved_at,order_delivered_carrier_date,order_delivered_customer_date,order_estimated_delivery_date
early,c1,delivered,2018-01-01 10:00:00,2018-01-01 11:00:00,2018-01-02 10:00:00,2018-01-05 10:00:00,2018-01-10 00:00:00
same_day,c2,delivered,2018-01-01 10:00:00,2018-01-01 11:00:00,2018-01-02 10:00:00,2018-01-10 18:30:00,2018-01-10 00:00:00
late,c3,delivered,2018-01-01 10:00:00,2018-01-01 11:00:00,2018-01-02 10:00:00,2018-01-11 00:05:00,2018-01-10 00:00:00
in_transit,c4,shipped,2018-01-01 10:00:00,2018-01-01 11:00:00,2018-01-02 10:00:00,,2018-01-10 00:00:00
canceled,c5,canceled,2018-01-01 10:00:00,,,2018-01-20 10:00:00,2018-01-10 00:00:00
""",
    "order_items": """order_id,order_item_id,product_id,seller_id,shipping_limit_date,price,freight_value
early,1,p1,s1,2018-01-03 00:00:00,19.90,5.10
early,2,p2,s1,2018-01-03 00:00:00,100.00,0.00
late,1,p3,s1,2018-01-03 00:00:00,50.00,12.35
""",
}


@pytest.fixture(scope="session")
def engine():
    load_dotenv(ROOT / ".env")
    if not os.getenv("DATABASE_URL"):
        pytest.exit("DATABASE_URL is not set. Copy .env.example to .env first.")
    url = make_url(os.environ["DATABASE_URL"])
    test_url = url.set(database=f"{url.database}_test")

    admin = create_engine(url, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.exec_driver_sql(f'DROP DATABASE IF EXISTS "{test_url.database}"')
        conn.exec_driver_sql(f'CREATE DATABASE "{test_url.database}"')
    admin.dispose()

    test_engine = create_engine(test_url)
    yield test_engine
    test_engine.dispose()


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    for key, text in CSV.items():
        (tmp_path / FILES[key]).write_text(text, encoding="utf-8")
    return tmp_path


@pytest.fixture
def loaded(engine, data_dir):
    load(engine, data_dir)
    return engine
