# Pharmacy Data Pipeline

An educational batch pipeline using Python, PySpark, Spark SQL, MySQL, and Apache Airflow. It combines sales with patient, medicine, and pharmacy data, calculates line totals, and saves a partitioned Parquet dataset. MySQL mode reads the four source tables over JDBC and replaces the analytics table with the current batch.

## Project files

```text
pharmacy_data_pipeline/
├── data/                 # CSV and JSON sample inputs
├── dags/                 # Airflow DAG
├── output/               # Created by the Spark job
├── scripts/load_mysql.py # Loads sample files into MySQL source tables
├── sql/schema.sql        # Source and analytics tables
├── sql/analytics.sql     # Example reporting queries
└── src/pharmacy_etl.py   # PySpark + Spark SQL batch job
```

Sample inputs contain 10 patients, 3 pharmacies, 10 medicines, and 20 sale lines. Sales join to the three dimensions using `patient_id`, `medicine_id`, and `pharmacy_id`.

## Requirements

Use Java 17, Python 3.10+, and MySQL 8. Spark needs Java available as `JAVA_HOME`. Airflow is intended to run on Linux or WSL; it does not support native Windows execution. Install Airflow using its official constraints file for your Python version and platform, then install `pyspark` and `mysql-connector-python` from `requirements.txt` in the same environment.

## Run from files

From this project directory, install dependencies and run:

```bash
python -m venv .venv
# Linux / WSL
source .venv/bin/activate
pip install pyspark mysql-connector-python
spark-submit src/pharmacy_etl.py
```

The default output is `output/sales_analytics`, partitioned by sale date. Select another output directory with `--output`.

## Run with MySQL

Create the tables:

```bash
mysql -u root -p < sql/schema.sql
```

Set the connection environment variables from `.env.example` (or source a private `.env` file), then load the sample rows:

```bash
python scripts/load_mysql.py
```

Run Spark with the MySQL JDBC driver:

```bash
spark-submit --packages com.mysql:mysql-connector-j:8.4.0 src/pharmacy_etl.py --mysql
```

The job reads `patients`, `pharmacies`, `medicines`, and `sales` from MySQL, performs the joins using Spark SQL, writes Parquet, and replaces `sales_analytics` with the joined batch. The sample loader clears and reloads the four source tables each time it runs; it does not clear the analytics table.

## Airflow

Install Airflow in Linux or WSL using the official installation constraints for your Python version. Put this project directory on the Airflow host, configure `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD` in the scheduler and worker environment, and install Java, Spark, and the Python dependencies there. Set the MySQL schema and load the sample tables as above.

Set `AIRFLOW_HOME`, copy or link this project's `dags/pharmacy_daily_etl.py` into `$AIRFLOW_HOME/dags`, and start the scheduler and webserver. The DAG runs `spark-submit` daily and writes to the project's `output/sales_analytics` directory. Edit the DAG schedule if you want manual-only runs.

## SQL exploration

Open `sql/analytics.sql` for examples of revenue by pharmacy/category, daily sales totals, and prescription medicine sales by patient city. These queries use the denormalized `sales_analytics` table after a successful MySQL-mode run.
