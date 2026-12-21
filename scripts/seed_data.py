import argparse
import random
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from faker import Faker

from src.db import get_postgres_connection

SEED = 42
NUM_CUSTOMERS = 1_000
NUM_ORDERS = 5_000
STATUSES = ["completed", "pending", "cancelled"]
STATUS_WEIGHTS = [70, 20, 10]


def random_time_between(start: datetime, end: datetime) -> datetime:
    seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=random.randint(0, seconds))


def build_customers(fake: Faker, now: datetime) -> list[tuple]:
    rows = []
    for _ in range(NUM_CUSTOMERS):
        created_at = random_time_between(
            now - timedelta(days=90), now - timedelta(days=1)
        )
        rows.append((fake.name(), fake.unique.email(), created_at, created_at))
    return rows


def build_orders(customers: list[tuple], now: datetime) -> list[tuple]:
    rows = []
    for _ in range(NUM_ORDERS):
        customer_id, customer_created_at = random.choice(customers)
        created_at = random_time_between(customer_created_at, now)
        amount = Decimal(random.randint(500, 50_000)) / 100
        status = random.choices(STATUSES, weights=STATUS_WEIGHTS)[0]
        rows.append((customer_id, amount, status, created_at, created_at))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the source database.")
    parser.add_argument(
        "--reset", action="store_true", help="wipe existing data before seeding"
    )
    args = parser.parse_args()

    random.seed(SEED)
    Faker.seed(SEED)
    fake = Faker()
    now = datetime.now(timezone.utc)

    with get_postgres_connection() as conn:
        if args.reset:
            conn.execute(
                "TRUNCATE customers, orders, customer_change_events "
                "RESTART IDENTITY"
            )

        existing = conn.execute("SELECT count(*) FROM customers").fetchone()[0]
        if existing:
            raise SystemExit(
                f"customers already has {existing} rows. "
                "Use --reset to wipe and reseed."
            )

        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO customers (name, email, created_at, updated_at) "
                "VALUES (%s, %s, %s, %s)",
                build_customers(fake, now),
            )
            cur.execute("SELECT customer_id, created_at FROM customers")
            customers = cur.fetchall()
            cur.executemany(
                "INSERT INTO orders "
                "(customer_id, amount, status, created_at, updated_at) "
                "VALUES (%s, %s, %s, %s, %s)",
                build_orders(customers, now),
            )

    print(f"Seeded {NUM_CUSTOMERS} customers and {NUM_ORDERS} orders.")


if __name__ == "__main__":
    main()