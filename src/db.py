import psycopg
import snowflake.connector

from src.config import get_postgres_config, get_snowflake_config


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


def get_snowflake_connection() -> snowflake.connector.SnowflakeConnection:
    cfg = get_snowflake_config()
    return snowflake.connector.connect(
        account=cfg.account,
        user=cfg.user,
        private_key_file=str(cfg.private_key_path),
        role=cfg.role,
        warehouse=cfg.warehouse,
        database=cfg.database,
        schema=cfg.schema,
        login_timeout=30,
        enable_server_session_keep_alive_auto_detection=False,
    )