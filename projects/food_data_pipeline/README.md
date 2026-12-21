# Food Data Pipeline

A small relational food ordering dataset and ETL example. It reads multiple CSV and JSON files, joins order facts to customer, restaurant, and menu dimensions, and writes a denormalized analytics dataset to Parquet. Optional MySQL mode reads the same relational model with SQL joins and upserts the result to MySQL.

## Dataset

| File | Records | Format | Purpose |
|---|---:|---|---|
| `data/orders.csv` | 25 | CSV | Order line facts with dimension IDs |
| `data/orders.json` | 15 | JSON | More order line facts; includes overlapping IDs for deduplication |
| `data/customers.csv` | 38 | CSV | Customer dimension and contact/location attributes |
| `data/restaurants.json` | 3 | JSON | Restaurant dimension and cuisine/location attributes |
| `data/menu_items.csv` | 38 | CSV | Menu dimension with category, price, and vegetarian flag |

Order sources have `customer_id`, `restaurant_id`, and `menu_item_id` keys. The pipeline performs three many-to-one joins:

1. Orders → customers on `customer_id`
2. Orders → restaurants on `restaurant_id`
3. Orders → menu items on `menu_item_id`

The result includes customer, restaurant, and item details alongside quantity, price, date, and calculated `total_amount`. Duplicate order IDs across source files are reduced to one row.

## Setup

Use Python 3.10 or newer. From this folder:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run with local files

```bash
python food_pipeline.py
```

This writes `output/food_orders.parquet`. You can select a different path:

```bash
python food_pipeline.py --parquet output/daily_orders.parquet
```

## Run with MySQL

Create the schema and configure `.env` using `.env.example`:

```bash
mysql -u root -p < sql/schema.sql
```

Load the sample dimensions and facts from Python (from this project folder):

```python
import pandas as pd
from sqlalchemy import create_engine

engine = create_engine("mysql+mysqlconnector://root:password@localhost/food_orders")
pd.read_csv("data/customers.csv").to_sql("customers", engine, if_exists="append", index=False)
pd.read_json("data/restaurants.json").to_sql("restaurants", engine, if_exists="append", index=False)
pd.read_csv("data/menu_items.csv").to_sql("menu_items", engine, if_exists="append", index=False)
orders = pd.concat([
    pd.read_csv("data/orders.csv"),
    pd.read_json("data/orders.json"),
], ignore_index=True).drop_duplicates("order_id")
orders[["order_id", "customer_id", "restaurant_id", "menu_item_id", "quantity", "unit_price", "order_date"]].to_sql(
    "orders", engine, if_exists="append", index=False
)
```

Then run the pipeline in MySQL mode:

```bash
python food_pipeline.py --mysql
```

MySQL mode reads the fact and dimension tables through SQL joins, combines those results with local file rows, then writes the joined output to `order_analytics` and Parquet. The DDL for source and output tables is in `sql/schema.sql`.

## Main code to explore

- `read_csv()` and `read_json()` load the different files.
- `join_food_data()` validates keys and performs the three pandas joins.
- `read_mysql()` demonstrates equivalent SQL joins.
- `write_mysql()` and `write_parquet()` save the enriched output.
