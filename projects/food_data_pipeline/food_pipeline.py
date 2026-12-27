"""Join food order facts to customer, restaurant, and menu dimensions."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import mysql.connector
import pandas as pd
from dotenv import load_dotenv


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
REQUIRED_COLUMNS = {"order_id", "customer_id", "restaurant_id", "menu_item_id",
                    "quantity", "unit_price", "order_date"}


def read_csv(path: Path) -> pd.DataFrame:
    """Read a CSV file."""
    return pd.read_csv(path)


def read_json(path: Path) -> pd.DataFrame:
    """Read a JSON array."""
    return pd.read_json(path)


def mysql_connection():
    """Connect using MYSQL_* settings loaded from the environment."""
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"],
        password=os.environ["MYSQL_PASSWORD"],
        database=os.environ["MYSQL_DATABASE"],
    )


def read_mysql() -> pd.DataFrame:
    """Read order facts joined to all three MySQL dimension tables."""
    connection = mysql_connection()
    try:
        query = """SELECT o.order_id, o.customer_id, c.customer_name, c.email,
            c.city AS customer_city, o.restaurant_id, r.restaurant_name AS restaurant,
            r.city AS restaurant_city, r.cuisine, o.menu_item_id, m.item_name AS item,
            m.category, m.list_price, m.is_vegetarian, o.quantity, o.unit_price,
            o.order_date
            FROM orders o
            JOIN customers c ON o.customer_id = c.customer_id
            JOIN restaurants r ON o.restaurant_id = r.restaurant_id
            JOIN menu_items m ON o.menu_item_id = m.menu_item_id"""
        cursor = connection.cursor(dictionary=True)
        cursor.execute(query)
        return pd.DataFrame(cursor.fetchall())
    finally:
        if "cursor" in locals():
            cursor.close()
        connection.close()


def join_food_data(orders: pd.DataFrame, customers: pd.DataFrame,
                   restaurants: pd.DataFrame, menu_items: pd.DataFrame) -> pd.DataFrame:
    """Join order rows to dimensions, validate keys, and calculate line totals."""
    missing = REQUIRED_COLUMNS - set(orders.columns)
    if missing:
        raise ValueError(f"Order data is missing columns: {', '.join(sorted(missing))}")

    customers = customers.rename(columns={"city": "customer_city"}).copy()
    restaurants = restaurants.rename(columns={
        "restaurant_name": "restaurant",
        "city": "restaurant_city",
    }).copy()
    menu_items = menu_items.rename(columns={"item_name": "item"}).copy()

    result = orders.copy()
    # Keep the dimension tables authoritative when source facts also contain labels.
    result = result.drop(columns=[
        "customer_name", "restaurant", "item", "category", "email", "customer_city",
        "restaurant_city", "cuisine", "list_price", "is_vegetarian",
    ], errors="ignore")
    result = result.dropna(subset=list(REQUIRED_COLUMNS))
    result["order_id"] = pd.to_numeric(result["order_id"], errors="coerce")
    result["quantity"] = pd.to_numeric(result["quantity"], errors="coerce")
    result["unit_price"] = pd.to_numeric(result["unit_price"], errors="coerce")
    result["order_date"] = pd.to_datetime(result["order_date"], errors="coerce")
    result = result.dropna(subset=["order_id", "quantity", "unit_price", "order_date"])
    result = result[(result["quantity"] > 0) & (result["unit_price"] >= 0)]
    result["order_id"] = result["order_id"].astype("int64")
    result["quantity"] = result["quantity"].astype("int64")
    for key in ("customer_id", "restaurant_id", "menu_item_id"):
        result[key] = pd.to_numeric(result[key], errors="coerce")
    result = result.dropna(subset=["customer_id", "restaurant_id", "menu_item_id"])
    result[["customer_id", "restaurant_id", "menu_item_id"]] = result[
        ["customer_id", "restaurant_id", "menu_item_id"]].astype("int64")
    result = result.merge(customers, on="customer_id", how="inner", validate="many_to_one")
    result = result.merge(restaurants, on="restaurant_id", how="inner", validate="many_to_one")
    result = result.merge(menu_items, on=["menu_item_id", "restaurant_id"], how="inner",
                          validate="many_to_one")
    result["total_amount"] = (result["quantity"] * result["unit_price"]).round(2)
    result = result.sort_values("order_date").drop_duplicates("order_id", keep="last")
    result["order_date"] = result["order_date"].dt.date
    return result.reset_index(drop=True)


def write_mysql(orders: pd.DataFrame) -> None:
    """Insert joined rows into the MySQL analytics table."""
    if orders.empty:
        print("No valid orders to write to MySQL.")
        return
    connection = mysql_connection()
    query = """INSERT INTO order_analytics
        (order_id, customer_id, customer_name, customer_email, customer_city,
         restaurant_id, restaurant, restaurant_city, cuisine, menu_item_id,
         item, category, quantity, unit_price, order_date, total_amount)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE customer_id=VALUES(customer_id),
        customer_name=VALUES(customer_name), customer_email=VALUES(customer_email),
        customer_city=VALUES(customer_city), restaurant_id=VALUES(restaurant_id),
        restaurant=VALUES(restaurant), restaurant_city=VALUES(restaurant_city),
        cuisine=VALUES(cuisine), menu_item_id=VALUES(menu_item_id), item=VALUES(item),
        category=VALUES(category), quantity=VALUES(quantity), unit_price=VALUES(unit_price),
        order_date=VALUES(order_date), total_amount=VALUES(total_amount)"""
    columns = ["order_id", "customer_id", "customer_name", "customer_email", "customer_city",
               "restaurant_id", "restaurant", "restaurant_city", "cuisine", "menu_item_id",
               "item", "category", "quantity", "unit_price", "order_date", "total_amount"]
    orders = orders.rename(columns={
        "email": "customer_email",
        "city": "customer_city",
        "restaurant_name": "restaurant",
        "item_name": "item",
    }).copy()
    missing = [column for column in columns if column not in orders.columns]
    if missing:
        raise ValueError(
            "Cannot write MySQL analytics data; missing columns: "
            + ", ".join(missing)
        )
    try:
        cursor = connection.cursor()
        cursor.executemany(query, [tuple(row) for row in orders[columns].itertuples(index=False, name=None)])
        connection.commit()
        cursor.close()
    finally:
        connection.close()


def write_parquet(orders: pd.DataFrame, path: Path) -> None:
    """Write normalized orders as a compressed Parquet file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    orders.to_parquet(path, index=False, engine="pyarrow", compression="snappy")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql", action="store_true", help="read existing MySQL orders and write results back")
    parser.add_argument("--parquet", type=Path, default=PROJECT_DIR / "output" / "food_orders.parquet",
                        help="Parquet output path (default: output/food_orders.parquet)")
    args = parser.parse_args()

    load_dotenv(PROJECT_DIR / ".env")
    orders = pd.concat([read_csv(DATA_DIR / "orders.csv"), read_json(DATA_DIR / "orders.json")], ignore_index=True)
    customers = read_csv(DATA_DIR / "customers.csv")
    restaurants = read_json(DATA_DIR / "restaurants.json")
    menu_items = read_csv(DATA_DIR / "menu_items.csv")
    if args.mysql:
        mysql_orders = read_mysql()
        orders = pd.concat([orders, mysql_orders], ignore_index=True)

    orders = join_food_data(orders, customers, restaurants, menu_items)
    write_parquet(orders, args.parquet)
    print(f"Joined {len(orders)} unique order lines across customers, restaurants, and menu items; wrote {args.parquet}")
    if args.mysql:
        write_mysql(orders)
        print("Upserted orders into MySQL table 'order_analytics'.")


if __name__ == "__main__":
    main()
