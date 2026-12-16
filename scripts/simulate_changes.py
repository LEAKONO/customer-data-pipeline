import random
from decimal import Decimal

from faker import Faker

from src.db import get_postgres_connection

NEW_CUSTOMERS = 100
HARD_DELETED_CUSTOMERS = 10
UPDATED_CUSTOMERS = 50
SOFT_DELETED_CUSTOMERS = 20
NEW_ORDERS = 200
COMPLETED_ORDERS = 30


def main() -> None:
    fake = Faker()
    summary = {}

    with get_postgres_connection() as conn:
        with conn.cursor() as cur:
            # 1. New customers
            cur.executemany(
                "INSERT INTO customers (name, email) VALUES (%s, %s) "
                "ON CONFLICT (email) DO NOTHING",
                [(fake.name(), fake.unique.email()) for _ in range(NEW_CUSTOMERS)],
            )
            summary["customers inserted"] = cur.rowcount

            # 2. Hard deletes: only customers with no orders, created before this run
            cur.execute(
                """
                DELETE FROM customers
                WHERE customer_id IN (
                    SELECT c.customer_id
                    FROM customers c
                    WHERE c.created_at < now()
                      AND NOT EXISTS (
                          SELECT 1 FROM orders o
                          WHERE o.customer_id = c.customer_id
                      )
                    ORDER BY random()
                    LIMIT %s
                )
                """,
                (HARD_DELETED_CUSTOMERS,),
            )
            summary["customers hard-deleted"] = cur.rowcount

            # 3. Customer updates
            cur.execute(
                "SELECT customer_id FROM customers WHERE NOT is_deleted "
                "ORDER BY random() LIMIT %s",
                (UPDATED_CUSTOMERS,),
            )
            ids = [row[0] for row in cur.fetchall()]
            cur.executemany(
                "UPDATE customers SET name = %s WHERE customer_id = %s",
                [(fake.name(), customer_id) for customer_id in ids],
            )
            summary["customers updated"] = len(ids)

            # 4. Soft deletes
            cur.execute(
                """
                UPDATE customers SET is_deleted = TRUE
                WHERE customer_id IN (
                    SELECT customer_id FROM customers
                    WHERE NOT is_deleted
                    ORDER BY random()
                    LIMIT %s
                )
                """,
                (SOFT_DELETED_CUSTOMERS,),
            )
            summary["customers soft-deleted"] = cur.rowcount

            # 5. New orders for active customers
            cur.execute("SELECT customer_id FROM customers WHERE NOT is_deleted")
            active_ids = [row[0] for row in cur.fetchall()]
            cur.executemany(
                "INSERT INTO orders (customer_id, amount, status) "
                "VALUES (%s, %s, 'pending')",
                [
                    (
                        random.choice(active_ids),
                        Decimal(random.randint(500, 50_000)) / 100,
                    )
                    for _ in range(NEW_ORDERS)
                ],
            )
            summary["orders inserted"] = cur.rowcount

            # 6. Existing pending orders become completed
            cur.execute(
                """
                UPDATE orders SET status = 'completed'
                WHERE order_id IN (
                    SELECT order_id FROM orders
                    WHERE status = 'pending' AND created_at < now()
                    ORDER BY random()
                    LIMIT %s
                )
                """,
                (COMPLETED_ORDERS,),
            )
            summary["orders completed"] = cur.rowcount

    for label, count in summary.items():
        print(f"{label}: {count}")


if __name__ == "__main__":
    main()