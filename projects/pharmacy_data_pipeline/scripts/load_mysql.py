"""Load the bundled CSV and JSON sample files into MySQL source tables."""

import csv
import json
import os
from pathlib import Path

import mysql.connector


ROOT = Path(__file__).resolve().parents[1]


def csv_rows(path: Path):
    with path.open(encoding="utf-8", newline="") as file:
        yield from csv.DictReader(file)


def load_table(cursor, table: str, columns: list[str], rows) -> None:
    placeholders = ", ".join(["%s"] * len(columns))
    names = ", ".join(f"`{name}`" for name in columns)
    query = f"INSERT INTO `{table}` ({names}) VALUES ({placeholders})"
    cursor.executemany(query, [tuple(row[column] for column in columns) for row in rows])


def main() -> None:
    connection = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.environ["MYSQL_USER"], password=os.environ["MYSQL_PASSWORD"],
        database=os.environ.get("MYSQL_DATABASE", "pharmacy"),
    )
    try:
        cursor = connection.cursor()
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        for table in ("sales", "medicines", "pharmacies", "patients"):
            cursor.execute(f"TRUNCATE TABLE `{table}`")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")

        load_table(cursor, "patients", ["patient_id", "patient_name", "age", "city"],
                   list(csv_rows(ROOT / "data" / "patients.csv")))
        load_table(cursor, "pharmacies", ["pharmacy_id", "pharmacy_name", "city"],
                   json.loads((ROOT / "data" / "pharmacies.json").read_text(encoding="utf-8")))
        medicines = list(csv_rows(ROOT / "data" / "medicines.csv"))
        for medicine in medicines:
            medicine["requires_prescription"] = medicine["requires_prescription"].strip().lower() == "true"
        load_table(cursor, "medicines", ["medicine_id", "medicine_name", "category", "unit_price", "requires_prescription"],
                   medicines)
        load_table(cursor, "sales", ["sale_id", "patient_id", "medicine_id", "pharmacy_id", "quantity", "sale_date"],
                   json.loads((ROOT / "data" / "sales.json").read_text(encoding="utf-8")))
        connection.commit()
        cursor.close()
        print("Loaded sample patients, pharmacies, medicines, and sales into MySQL.")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
