"""Reset and load the bundled food sample data into MySQL source tables."""

import csv
import json
import os
from pathlib import Path

import mysql.connector


ROOT = Path(__file__).resolve().parents[1]


def csv_rows(path: Path):
    with path.open(encoding="utf-8", newline="") as file:
        yield from csv.DictReader(file)


def insert_rows(cursor, table: str, columns: list[str], rows) -> None:
    names = ", ".join(f"`{column}`" for column in columns)
    values = ", ".join(["%s"] * len(columns))
    cursor.executemany(
        f"INSERT INTO `{table}` ({names}) VALUES ({values})",
        [tuple(row[column] for column in columns) for row in rows],
    )


def main() -> None:
    connection = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"],
        database=os.getenv("MYSQL_DATABASE", "food_orders"),
    )
    try:
        cursor = connection.cursor()
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        for table in ("orders", "menu_items", "restaurants", "customers"):
            cursor.execute(f"TRUNCATE TABLE `{table}`")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")

        insert_rows(cursor, "customers", ["customer_id", "customer_name", "email", "city", "signup_date"],
                    list(csv_rows(ROOT / "data" / "customers.csv")))
        insert_rows(cursor, "restaurants", ["restaurant_id", "restaurant_name", "city", "cuisine"],
                    json.loads((ROOT / "data" / "restaurants.json").read_text(encoding="utf-8")))
        menu_items = list(csv_rows(ROOT / "data" / "menu_items.csv"))
        for item in menu_items:
            item["is_vegetarian"] = item["is_vegetarian"].strip().lower() == "true"
        insert_rows(cursor, "menu_items", ["menu_item_id", "restaurant_id", "item_name", "category", "list_price", "is_vegetarian"],
                    menu_items)
        records = list(csv_rows(ROOT / "data" / "orders.csv"))
        records += json.loads((ROOT / "data" / "orders.json").read_text(encoding="utf-8"))
        unique_orders = {int(row["order_id"]): row for row in records}.values()
        order_columns = ["order_id", "customer_id", "restaurant_id", "menu_item_id", "quantity", "unit_price", "order_date"]
        insert_rows(cursor, "orders", order_columns, unique_orders)
        connection.commit()
        cursor.close()
        print("Loaded food dimension and order rows into MySQL.")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
