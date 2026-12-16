import logging
from datetime import datetime, timedelta

import psycopg

logger = logging.getLogger(__name__)

LOOKBACK = timedelta(minutes=5)


def get_run_upper_bound(conn: psycopg.Connection) -> datetime:
    return conn.execute("SELECT now()").fetchone()[0]


def extract_customers(
    conn: psycopg.Connection, watermark: datetime, upper_bound: datetime
) -> list[tuple]:
    rows = conn.execute(
        """
        SELECT customer_id, name, email, is_deleted, created_at, updated_at
        FROM customers
        WHERE updated_at > %s AND updated_at <= %s
        ORDER BY updated_at, customer_id
        """,
        (watermark - LOOKBACK, upper_bound),
    ).fetchall()
    logger.info("Extracted %d customer rows", len(rows))
    return rows


def extract_orders(
    conn: psycopg.Connection, watermark: datetime, upper_bound: datetime
) -> list[tuple]:
    rows = conn.execute(
        """
        SELECT order_id, customer_id, amount, status, created_at, updated_at
        FROM orders
        WHERE updated_at > %s AND updated_at <= %s
        ORDER BY updated_at, order_id
        """,
        (watermark - LOOKBACK, upper_bound),
    ).fetchall()
    logger.info("Extracted %d order rows", len(rows))
    return rows


def extract_delete_events(
    conn: psycopg.Connection, last_event_id: int
) -> list[tuple]:
    rows = conn.execute(
        """
        SELECT event_id, customer_id, operation, changed_at
        FROM customer_change_events
        WHERE event_id > %s
        ORDER BY event_id
        """,
        (last_event_id,),
    ).fetchall()
    logger.info("Extracted %d delete events", len(rows))
    return rows
