import psycopg

from src.config import get_postgres_config


def get_postgres_connection() -> psycopg.Connection:
    cfg = get_postgres_config()
    return psycopg.connect(
        host=cfg.host,
        port=cfg.port,
        dbname=cfg.database,
        user=cfg.user,
        password=cfg.password,
        connect_timeout=10,
    )