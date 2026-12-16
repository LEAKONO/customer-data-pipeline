import logging
from pathlib import Path

import psycopg
from snowflake.connector import SnowflakeConnection

from src.extract import (
    extract_customers,
    extract_delete_events,
    extract_orders,
    get_run_upper_bound,
)

logger = logging.getLogger(__name__)

SQL_DIR = Path(__file__).resolve().parent.parent / "sql" / "snowflake"
BATCH_SIZE = 1_000

LANDING_TABLES = [
    "customers_landing",
    "orders_landing",
    "customer_change_events_landing",
]

INSERT_CUSTOMERS = (
    "INSERT INTO customers_landing "
    "(customer_id, name, email, is_deleted, created_at, updated_at) "
    "VALUES (%s, %s, %s, %s, %s, %s)"
)
INSERT_ORDERS = (
    "INSERT INTO orders_landing "
    "(order_id, customer_id, amount, status, created_at, updated_at) "
    "VALUES (%s, %s, %s, %s, %s, %s)"
)
INSERT_EVENTS = (
    "INSERT INTO customer_change_events_landing "
    "(event_id, customer_id, operation, changed_at) "
    "VALUES (%s, %s, %s, %s)"
)


def _read_sql(name: str) -> str:
    return (SQL_DIR / f"{name}.sql").read_text().strip().rstrip(";")


def _insert_in_batches(cur, sql: str, rows: list[tuple]) -> None:
    for start in range(0, len(rows), BATCH_SIZE):
        cur.executemany(sql, rows[start : start + BATCH_SIZE])


def _read_watermarks(cur) -> dict:
    cur.execute(
        "SELECT source_name, watermark_ts, watermark_id FROM pipeline_control"
    )
    return {name: (ts, wid) for name, ts, wid in cur.fetchall()}


def _record_failure(sf_conn: SnowflakeConnection) -> None:
    try:
        sf_conn.autocommit(True)
        sf_conn.cursor().execute(
            "UPDATE pipeline_control "
            "SET last_run_at = CURRENT_TIMESTAMP(), last_status = 'FAILED'"
        )
    except Exception:
        logger.exception("Could not record failure status")


def run_load(pg_conn: psycopg.Connection, sf_conn: SnowflakeConnection) -> dict:
    sf_conn.autocommit(False)
    cur = sf_conn.cursor()
    try:
        watermarks = _read_watermarks(cur)
        customers_wm, _ = watermarks["customers"]
        orders_wm, _ = watermarks["orders"]
        _, last_event_id = watermarks["customer_change_events"]

        upper_bound = get_run_upper_bound(pg_conn)
        customers = extract_customers(pg_conn, customers_wm, upper_bound)
        orders = extract_orders(pg_conn, orders_wm, upper_bound)
        events = extract_delete_events(pg_conn, last_event_id)

        for table in LANDING_TABLES:
            cur.execute(f"DELETE FROM {table}")
        _insert_in_batches(cur, INSERT_CUSTOMERS, customers)
        _insert_in_batches(cur, INSERT_ORDERS, orders)
        _insert_in_batches(cur, INSERT_EVENTS, events)

        results = {}
        for step in ("merge_customers", "merge_orders", "apply_deletes"):
            cur.execute(_read_sql(step))
            results[step] = cur.fetchone()
            logger.info("%s -> %s", step, results[step])

        new_event_id = events[-1][0] if events else last_event_id
        cur.execute(
            "UPDATE pipeline_control "
            "SET watermark_ts = %s, last_run_at = CURRENT_TIMESTAMP(), "
            "last_status = 'SUCCESS' "
            "WHERE source_name IN ('customers', 'orders')",
            (upper_bound,),
        )
        cur.execute(
            "UPDATE pipeline_control "
            "SET watermark_id = %s, last_run_at = CURRENT_TIMESTAMP(), "
            "last_status = 'SUCCESS' "
            "WHERE source_name = 'customer_change_events'",
            (new_event_id,),
        )
        sf_conn.commit()
    except Exception:
        sf_conn.rollback()
        logger.exception("Load failed; transaction rolled back, watermarks unchanged")
        _record_failure(sf_conn)
        raise

    summary = {
        "customers_extracted": len(customers),
        "orders_extracted": len(orders),
        "delete_events": len(events),
        **results,
    }
    logger.info("Load complete: %s", summary)
    return summary
