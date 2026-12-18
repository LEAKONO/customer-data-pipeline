import sys

from src.db import get_postgres_connection, get_snowflake_connection

# (name, postgres query, snowflake query): the two results must be equal
COMPARISONS = [
    (
        "active customers",
        "SELECT count(*) FROM customers WHERE NOT is_deleted",
        "SELECT count(*) FROM customers WHERE NOT is_deleted",
    ),
    (
        "soft-deleted customers",
        "SELECT count(*) FROM customers WHERE is_deleted",
        "SELECT count(*) FROM customers "
        "WHERE is_deleted AND _hard_deleted_at IS NULL",
    ),
    (
        "hard-deleted customers",
        "SELECT count(*) FROM customer_change_events WHERE operation = 'DELETE'",
        "SELECT count(*) FROM customers WHERE _hard_deleted_at IS NOT NULL",
    ),
    (
        "orders",
        "SELECT count(*) FROM orders",
        "SELECT count(*) FROM orders",
    ),
    (
        "order amount total",
        "SELECT coalesce(sum(amount), 0) FROM orders",
        "SELECT coalesce(sum(amount), 0) FROM orders",
    ),
    (
        "latest customer update",
        "SELECT max(updated_at) FROM customers",
        "SELECT max(updated_at) FROM customers WHERE _hard_deleted_at IS NULL",
    ),
    (
        "latest order update",
        "SELECT max(updated_at) FROM orders",
        "SELECT max(updated_at) FROM orders",
    ),
]

# (name, snowflake query): the result must be 0
INTEGRITY = [
    (
        "duplicate customer ids",
        "SELECT count(*) - count(DISTINCT customer_id) FROM customers",
    ),
    (
        "duplicate order ids",
        "SELECT count(*) - count(DISTINCT order_id) FROM orders",
    ),
    (
        "control rows not SUCCESS",
        "SELECT count(*) FROM pipeline_control "
        "WHERE last_status IS DISTINCT FROM 'SUCCESS'",
    ),
]


def scalar(cur, sql):
    cur.execute(sql)
    return cur.fetchone()[0]


def main() -> int:
    failures = 0
    with get_postgres_connection() as pg_conn, get_snowflake_connection() as sf_conn:
        pg, sf = pg_conn.cursor(), sf_conn.cursor()
        print(f"{'CHECK':<28}{'POSTGRES':>28}{'SNOWFLAKE':>28}  RESULT")
        for name, pg_sql, sf_sql in COMPARISONS:
            source, target = scalar(pg, pg_sql), scalar(sf, sf_sql)
            ok = source == target
            failures += not ok
            status = "PASS" if ok else "FAIL"
            print(f"{name:<28}{str(source):>28}{str(target):>28}  {status}")
        for name, sf_sql in INTEGRITY:
            value = scalar(sf, sf_sql)
            ok = value == 0
            failures += not ok
            status = "PASS" if ok else "FAIL"
            print(f"{name:<28}{'-':>28}{str(value):>28}  {status}")
    print(f"\n{failures} check(s) failed" if failures else "\nAll checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
