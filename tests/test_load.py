import pytest
from pandas.errors import DatabaseError
from sqlalchemy.exc import IntegrityError

from etl.load import FILES, load


def query(engine, sql):
    with engine.connect() as conn:
        return conn.exec_driver_sql(sql).all()


def test_row_counts_and_duplicate_removed(engine, data_dir):
    counts = load(engine, data_dir)
    assert counts == {
        "customers": (6, 5),  # c5 appears twice in the CSV
        "sellers": (1, 1),
        "products": (3, 3),
        "orders": (5, 5),
        "order_items": (3, 3),
    }


def test_running_twice_changes_nothing(engine, data_dir):
    load(engine, data_dir)
    before = query(engine, "SELECT * FROM orders ORDER BY order_id")
    load(engine, data_dir)
    assert query(engine, "SELECT * FROM orders ORDER BY order_id") == before


@pytest.mark.parametrize("order_id, expected", [
    ("early", False),
    ("same_day", False),    # arrived in the evening of the promised day
    ("late", True),         # arrived five minutes into the next day
    ("in_transit", None),
    ("canceled", None),
])
def test_late_rule(loaded, order_id, expected):
    rows = dict(query(loaded, "SELECT order_id, is_late FROM orders"))
    assert rows[order_id] is expected


def test_text_is_tidied_and_zip_keeps_leading_zero(loaded):
    rows = query(loaded, "SELECT zip_prefix, city, state FROM customers "
                         "WHERE customer_id = 'c1'")
    assert rows == [("01001", "sao paulo", "SP")]


def test_product_category_fallbacks_and_missing_weight(loaded):
    rows = query(loaded, "SELECT product_id, category, weight_g FROM products "
                         "ORDER BY product_id")
    assert rows == [
        ("p1", "health_beauty", 500),
        ("p2", "pc_gamer", None),  # no translation, and a weight of 0
        ("p3", "unknown", None),
    ]


def test_failed_load_keeps_old_data(loaded, data_dir):
    path = data_dir / FILES["order_items"]
    path.write_text(path.read_text() + "ghost,1,p1,s1,2018-01-03 00:00:00,1.00,1.00\n")
    # pandas 3 reports this as DatabaseError, pandas 2 as IntegrityError
    with pytest.raises((DatabaseError, IntegrityError), match="foreign key"):
        load(loaded, data_dir)
    assert query(loaded, "SELECT count(*) FROM order_items") == [(3,)]


def test_missing_file_is_named(engine, data_dir):
    (data_dir / FILES["orders"]).unlink()
    with pytest.raises(FileNotFoundError, match="olist_orders_dataset.csv"):
        load(engine, data_dir)
