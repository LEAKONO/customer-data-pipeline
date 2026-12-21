import logging
import sys

from src.db import get_postgres_connection, get_snowflake_connection
from src.load import run_load
from src.logger import setup_logging

logger = logging.getLogger(__name__)


def main() -> int:
    setup_logging()
    logger.info("Pipeline started")
    try:
        with get_postgres_connection() as pg_conn, get_snowflake_connection() as sf_conn:
            summary = run_load(pg_conn, sf_conn)
    except Exception as exc:
        logger.error("Pipeline failed: %s", exc)
        return 1
    logger.info("Pipeline finished: %s", summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
