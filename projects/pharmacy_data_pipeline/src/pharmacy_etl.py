"""PySpark ETL for pharmacy sales, with optional MySQL input and output."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from pyspark.sql import SparkSession


PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"


def mysql_options() -> dict[str, str]:
    return {
        "url": (f"jdbc:mysql://{os.getenv('MYSQL_HOST', 'localhost')}:{os.getenv('MYSQL_PORT', '3306')}"
                f"/{os.environ['MYSQL_DATABASE']}?useSSL=false&allowPublicKeyRetrieval=true"),
        "user": os.environ["MYSQL_USER"],
        "password": os.environ["MYSQL_PASSWORD"],
        "driver": "com.mysql.cj.jdbc.Driver",
    }


def load_files(spark: SparkSession):
    patients = spark.read.option("header", True).option("inferSchema", True).csv(str(DATA_DIR / "patients.csv"))
    pharmacies = spark.read.option("inferSchema", True).json(str(DATA_DIR / "pharmacies.json"))
    medicines = spark.read.option("header", True).option("inferSchema", True).csv(str(DATA_DIR / "medicines.csv"))
    sales = spark.read.option("inferSchema", True).json(str(DATA_DIR / "sales.json"))
    return patients, pharmacies, medicines, sales


def load_mysql(spark: SparkSession, options: dict[str, str]):
    def table(name: str):
        return spark.read.format("jdbc").options(**options, dbtable=name).load()

    return table("patients"), table("pharmacies"), table("medicines"), table("sales")


def enrich_sales(spark: SparkSession, patients, pharmacies, medicines, sales):
    """Register inputs and use Spark SQL to join the four pharmacy datasets."""
    sales.createOrReplaceTempView("sales")
    patients.createOrReplaceTempView("patients")
    pharmacies.createOrReplaceTempView("pharmacies")
    medicines.createOrReplaceTempView("medicines")
    return spark.sql("""
        SELECT s.sale_id, CAST(s.sale_date AS DATE) AS sale_date, s.quantity,
               p.patient_id, p.patient_name, p.age, p.city AS patient_city,
               ph.pharmacy_id, ph.pharmacy_name, ph.city AS pharmacy_city,
               m.medicine_id, m.medicine_name, m.category,
               m.requires_prescription,
               CAST(m.unit_price AS DECIMAL(10, 2)) AS unit_price,
               CAST(s.quantity * m.unit_price AS DECIMAL(12, 2)) AS sale_total
        FROM sales s
        INNER JOIN patients p ON s.patient_id = p.patient_id
        INNER JOIN pharmacies ph ON s.pharmacy_id = ph.pharmacy_id
        INNER JOIN medicines m ON s.medicine_id = m.medicine_id
        WHERE s.quantity > 0
    """)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mysql", action="store_true", help="read source tables and append output using MySQL JDBC")
    parser.add_argument("--output", type=Path, default=PROJECT_DIR / "output" / "sales_analytics",
                        help="Parquet output directory")
    args = parser.parse_args()

    spark = SparkSession.builder.appName("PharmacySalesETL").getOrCreate()
    try:
        if args.mysql:
            options = mysql_options()
            inputs = load_mysql(spark, options)
        else:
            inputs = load_files(spark)

        enriched = enrich_sales(spark, *inputs)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        enriched.write.mode("overwrite").partitionBy("sale_date").parquet(str(args.output))
        print(f"Wrote pharmacy analytics Parquet dataset to {args.output}")

        if args.mysql:
            (enriched.write.format("jdbc").options(**mysql_options(), dbtable="sales_analytics")
             .mode("overwrite").save())
            print("Replaced MySQL table contents with the current enriched batch.")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
