-- One row per order in Olist's customer file. customer_unique_id is the real person.
CREATE TABLE IF NOT EXISTS customers (
    customer_id        TEXT PRIMARY KEY,
    customer_unique_id TEXT NOT NULL,
    zip_prefix         TEXT NOT NULL,
    city               TEXT NOT NULL,
    state              CHAR(2) NOT NULL
);

CREATE TABLE IF NOT EXISTS sellers (
    seller_id  TEXT PRIMARY KEY,
    zip_prefix TEXT NOT NULL,
    city       TEXT NOT NULL,
    state      CHAR(2) NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    category   TEXT NOT NULL,
    weight_g   INTEGER CHECK (weight_g > 0),
    length_cm  INTEGER CHECK (length_cm > 0),
    height_cm  INTEGER CHECK (height_cm > 0),
    width_cm   INTEGER CHECK (width_cm > 0)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id                TEXT PRIMARY KEY,
    customer_id             TEXT NOT NULL REFERENCES customers (customer_id),
    status                  TEXT NOT NULL,
    purchased_at            TIMESTAMP NOT NULL,
    approved_at             TIMESTAMP,
    shipped_at              TIMESTAMP,
    delivered_at            TIMESTAMP,
    estimated_delivery_date DATE NOT NULL,
    -- The single definition of "late" for the whole project.
    -- NULL means the order was not delivered, so it is neither late nor on time.
    is_late BOOLEAN GENERATED ALWAYS AS (
        CASE WHEN status = 'delivered'
             THEN delivered_at::date > estimated_delivery_date
        END
    ) STORED
);

-- An order can hold several items, so the key is the pair.
CREATE TABLE IF NOT EXISTS order_items (
    order_id      TEXT NOT NULL REFERENCES orders (order_id),
    item_number   INTEGER NOT NULL,
    product_id    TEXT NOT NULL REFERENCES products (product_id),
    seller_id     TEXT NOT NULL REFERENCES sellers (seller_id),
    price         NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    freight_value NUMERIC(10, 2) NOT NULL CHECK (freight_value >= 0),
    PRIMARY KEY (order_id, item_number)
);

CREATE INDEX IF NOT EXISTS idx_orders_customer  ON orders (customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_purchased ON orders (purchased_at);
CREATE INDEX IF NOT EXISTS idx_items_product    ON order_items (product_id);
CREATE INDEX IF NOT EXISTS idx_items_seller     ON order_items (seller_id);
