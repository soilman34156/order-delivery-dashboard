# Order and Delivery Tracking Dashboard

Tracks on-time delivery, late orders and monthly trends for about 100,000 real
e-commerce orders, using PostgreSQL and Python.

**Status:** database and data loading are done. Next: SQL views and Power BI,
then a late-delivery model with an API, then a web app.

## Tables

```mermaid
erDiagram
    customers ||--o{ orders : places
    orders ||--o{ order_items : contains
    products ||--o{ order_items : "appears in"
    sellers ||--o{ order_items : ships
```

## Run it

You need Python 3.11 or newer, Git and Docker Desktop. Run every command from the
project folder.

1. Create a virtual environment.

   Windows (PowerShell):
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   copy .env.example .env
   ```
   Mac:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   cp .env.example .env
   ```

2. Install the packages and start the database.
   ```
   pip install -r requirements.txt
   docker compose up -d --wait
   ```

3. Run the tests. They use a separate database and don't need the dataset.
   ```
   pytest -v
   ```

4. Download the data from [Olist's GitHub](https://github.com/olist/work-at-olist-data)
   (Code > Download ZIP) and copy the CSV files from its `datasets` folder into `data/raw`.

5. Load it, then take a first look.
   ```
   python -m etl.load
   docker compose exec db psql -U orders -d orders -f /sql/checks.sql
   ```

## Design decisions

- **Late** means delivered on a later calendar day than promised. The rule lives in one
  place, the `is_late` column in `sql/schema.sql`. It is empty for undelivered orders.
- **Repeat loads are safe.** Each run replaces the data in one transaction, so a failed
  run leaves the previous data in place.
- **`customer_id` is unique per order** in this dataset. Use `customer_unique_id` to
  count people.
- **Zero weights and sizes are stored as missing**, since a product can't weigh 0 g.

## Data

Brazilian E-Commerce Public Dataset by [Olist](https://github.com/olist/work-at-olist-data).
The files are not included in this repository.
