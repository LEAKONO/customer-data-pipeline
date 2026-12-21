# Customer Data Pipeline

Incremental ingestion, change processing and analytics for e-commerce customer and order
data: **PostgreSQL → Python → Snowflake → dbt**, orchestrated by **Airflow**, with a
Power BI report on top.

> A production-inspired portfolio project built on synthetic data. It is not enterprise-grade
> or production-ready. See [limitations](docs/engineering_decisions.md).

**Status:** ingestion, transformation, data tests and orchestration are complete and tested.
A one-page Power BI report reads the star schema.

## Architecture

```mermaid
flowchart LR
    subgraph SRC["Source"]
        PG[("PostgreSQL<br/>customers, orders,<br/>customer_change_events")]
    end
    subgraph ING["Python ingestion"]
        EX["extract.py<br/>watermark + 5 min lookback"]
        LD["load.py<br/>one transaction"]
    end
    subgraph SF["Snowflake"]
        LAND["RAW landing tables"]
        RAW["RAW current state<br/>customers, orders"]
        CTRL[("pipeline_control<br/>watermarks")]
        STG["dbt staging views"]
        MART["dbt marts<br/>dim_customers, fact_orders"]
    end
    PBI["Power BI"]
    AF["Airflow DAG<br/>daily schedule"]

    PG --> EX --> LD --> LAND --> RAW
    LD --> CTRL
    CTRL -.-> EX
    RAW --> STG --> MART --> PBI
    AF -.-> EX
    AF -.-> STG
```

Step-by-step explanation of one run: [docs/architecture.md](docs/architecture.md)

## Report

A one-page Power BI report on the dbt star schema (`fact_orders`, `dim_customers`), connected through a read-only Snowflake role. Every number was checked against the source database. The data is synthetic, so the upward revenue trend reflects how the data was generated, not business growth.

![Power BI report overview](docs/images/report_overview.jpg)

## What it demonstrates

| Technique | Where |
|---|---|
| Initial full load and incremental loads | `src/extract.py`, `src/load.py` (the first run reads from 1970) |
| Timestamp watermark stored in a control table | `pipeline_control`, `src/load.py` |
| Upserts with Snowflake `MERGE` | `sql/snowflake/merge_customers.sql`, `merge_orders.sql` |
| Soft deletes | `is_deleted` flag, kept through staging and marts |
| Hard deletes with simulated CDC | Postgres trigger, `customer_change_events`, `apply_deletes.sql` |
| Idempotent, retry-safe loads | Update only if newer, single transaction with rollback |
| Logging, error handling, exit codes | `src/logger.py`, `src/pipeline.py` |
| Staging layer and star schema | dbt models: `stg_*`, `dim_customers`, `fact_orders` |
| Data quality tests | 12 dbt tests, plus `tests/validate_pipeline.py` reconciliation |
| Orchestration | Airflow DAG: ingest, `dbt run`, `dbt test` |
| Security basics | Key-pair auth, environment variables, least-privilege roles |

The hard-delete handling **imitates** change data capture with a trigger. It is not
equivalent to log-based CDC such as Debezium; the differences are described in
[docs/engineering_decisions.md](docs/engineering_decisions.md).

## Tech stack

Python, PostgreSQL, Snowflake, dbt, Apache Airflow, Power BI, Faker. Tested with Python 3.14,
PostgreSQL 18, Airflow 3.4.0 and dbt-core 1.13.0b1 on Ubuntu.

## Project structure

```
airflow/        DAG and environment settings
dbt/            dbt project: models, tests, profile, pinned requirements
docs/           architecture and engineering decisions
scripts/        synthetic data: seed_data.py, simulate_changes.py
sql/postgres/   source schema, triggers
sql/snowflake/  setup, tables, reporting role, MERGE and delete SQL
src/            extract, load, logging, pipeline entry point
tests/          source-to-warehouse reconciliation
```

## Setup

Prerequisites: Python 3, PostgreSQL, a Snowflake account (a trial works), and Git.

1. **Clone and create the main environment**
   ```bash
   git clone https://github.com/LEAKONO/customer-data-pipeline.git
   cd customer-data-pipeline
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. **Create the source database**
   ```bash
   sudo -u postgres psql -c "CREATE ROLE pipeline_user LOGIN PASSWORD 'change_me';"
   sudo -u postgres psql -c "CREATE DATABASE ecommerce_source OWNER pipeline_user;"
   psql -h localhost -U pipeline_user -d ecommerce_source -f sql/postgres/01_schema.sql
   ```
3. **Set up Snowflake.** In a Snowflake worksheet, run `sql/snowflake/01_setup.sql`.
4. **Create a key pair** for the pipeline user and register the public key:
   ```bash
   mkdir -p ~/.snowflake && chmod 700 ~/.snowflake
   openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.snowflake/pipeline_key.p8 -nocrypt
   chmod 600 ~/.snowflake/pipeline_key.p8
   openssl rsa -in ~/.snowflake/pipeline_key.p8 -pubout -out ~/.snowflake/pipeline_key.pub
   grep -v "PUBLIC KEY" ~/.snowflake/pipeline_key.pub | tr -d '\n'
   ```
   In Snowflake: `ALTER USER pipeline_svc SET RSA_PUBLIC_KEY = '<the printed key>';`
   Then run `sql/snowflake/02_tables.sql` and `sql/snowflake/03_reporting.sql`.
5. **Configure** by copying `.env.example` to `.env` and filling in your values. The file is
   git-ignored and must never be committed.
6. **Load source data and run the pipeline**
   ```bash
   python -m scripts.seed_data
   python -m src.pipeline
   ```
7. **Simulate a business day, then load the changes**
   ```bash
   python -m scripts.simulate_changes
   python -m src.pipeline
   ```
8. **Check that source and warehouse agree**
   ```bash
   python -m tests.validate_pipeline
   ```
9. **Build and test the dbt models** (separate environment)
   ```bash
   python3 -m venv .venv-dbt && source .venv-dbt/bin/activate
   pip install -r dbt/requirements.txt
   cd dbt && set -a && source ../.env && set +a
   dbt build
   ```
10. **Run the Airflow DAG** (separate environment)
    ```bash
    python3 -m venv .venv-airflow && source .venv-airflow/bin/activate
    pip install -r airflow/requirements.txt \
      --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.14.txt
    source airflow/airflow_env.sh
    airflow db migrate
    airflow dags test customer_pipeline
    ```

Do not run `scripts.seed_data --reset` after the first load unless you also empty the
Snowflake `raw` tables and reset `pipeline_control`; otherwise the two systems no longer match.

## What was verified

- Full load, then a replay of all history: no duplicates, and `MERGE` reports no changes.
- A forced failure before commit: tables and watermarks are unchanged, and a retry succeeds.
- 12 dbt tests pass, and an orphan order makes the relationships test fail.
- The reconciliation script fails when the source changes without a load, and passes after one.
- The Airflow DAG runs end to end, both from `dags test` and on its daily schedule.

## Limitations and next steps

Documented honestly in [docs/engineering_decisions.md](docs/engineering_decisions.md):
simulated CDC, a heuristic lookback window, row-by-row loading, local single-node
orchestration, and a beta dbt-core pin.
