from datetime import datetime, timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PYTHON = PROJECT_ROOT / ".venv" / "bin" / "python"
DBT = PROJECT_ROOT / ".venv-dbt" / "bin" / "dbt"
DBT_DIR = PROJECT_ROOT / "dbt"
LOAD_ENV = f"set -a; source {PROJECT_ROOT}/.env; set +a"

default_args = {
    "owner": "data-engineering",
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="customer_pipeline",
    description="Postgres to Snowflake incremental load, then dbt run and test",
    start_date=datetime(2026, 12, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["portfolio", "incremental"],
) as dag:
    ingest = BashOperator(
        task_id="ingest_postgres_to_snowflake",
        bash_command=f"cd {PROJECT_ROOT} && {PYTHON} -m src.pipeline",
    )
    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {DBT_DIR} && {LOAD_ENV} && {DBT} run",
    )
    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_DIR} && {LOAD_ENV} && {DBT} test",
    )

    ingest >> dbt_run >> dbt_test
