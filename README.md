# Batch 5 ETL projects

This repository contains two educational ETL projects:

- `projects/food_data_pipeline`: pandas joins across CSV and JSON, with MySQL and Parquet outputs.
- `projects/pharmacy_data_pipeline`: PySpark and Spark SQL joins, MySQL JDBC input/output, Parquet output, and an Airflow DAG.

## GitHub Actions

`.github/workflows/etl-projects.yml` runs both pipelines on pushes to `develop` and `main`, and on pull requests targeting `main`. It starts a disposable MySQL 8 service, creates and seeds each project's database, runs both MySQL-backed ETL jobs, and uploads the generated Parquet datasets as a workflow artifact. The pharmacy job installs the MySQL JDBC driver through `spark-submit --packages`.

Recommended promotion flow:

1. Work on a feature branch from `develop` and open a pull request into `develop`.
2. Merge after review and a passing Actions run.
3. Open a pull request from `develop` into `main`.
4. Merge after the `main` pull request's Actions run passes.

The workflow checks and runs code; branch protection and review rules must be enabled in GitHub repository settings to require the check before merge.

## Run the workflow locally

The GitHub-hosted workflow uses Ubuntu, Docker service containers, Python 3.11, and Java 17. To run the same workflow locally, install Docker Desktop, start its Linux container engine, and install [`act`](https://github.com/nektos/act). From the repository root:

```bash
act pull_request -W .github/workflows/etl-projects.yml -P ubuntu-latest=catthehacker/ubuntu:full-latest
```

Or run the workflow for the current branch push event:

```bash
act push -W .github/workflows/etl-projects.yml -P ubuntu-latest=catthehacker/ubuntu:full-latest
```

`act` uses Docker and downloads its runner image and the Spark JDBC package. On Windows, run it from WSL with Docker Desktop's WSL integration enabled. If `act` is unavailable, the exact ETL commands and prerequisites are documented in each project's README.

## Projects

See each project's README for its data model, setup, and run instructions:

- [Food pipeline](projects/food_data_pipeline/README.md)
- [Pharmacy pipeline](projects/pharmacy_data_pipeline/README.md)
