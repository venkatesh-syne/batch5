"""Airflow orchestration for the pharmacy PySpark batch."""

from datetime import datetime
from pathlib import Path

from airflow import DAG
from airflow.operators.bash import BashOperator


PROJECT_DIR = str(Path(__file__).resolve().parents[1])

with DAG(
    dag_id="pharmacy_daily_etl",
    description="Join pharmacy sales with patient, pharmacy, and medicine dimensions",
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["pharmacy", "pyspark", "mysql"],
) as dag:
    run_pharmacy_etl = BashOperator(
        task_id="run_pyspark_etl",
        bash_command=(
            "spark-submit --packages com.mysql:mysql-connector-j:8.4.0 "
            "{{ params.project_dir }}/src/pharmacy_etl.py --mysql "
            "--output {{ params.project_dir }}/output/sales_analytics"
        ),
        params={"project_dir": PROJECT_DIR},
    )
