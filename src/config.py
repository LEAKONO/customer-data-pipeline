import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


def _require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


@dataclass(frozen=True)
class PostgresConfig:
    host: str
    port: int
    database: str
    user: str
    password: str = field(repr=False)


def get_postgres_config() -> PostgresConfig:
    return PostgresConfig(
        host=_require("PG_HOST"),
        port=int(_require("PG_PORT")),
        database=_require("PG_DATABASE"),
        user=_require("PG_USER"),
        password=_require("PG_PASSWORD"),
    )

@dataclass(frozen=True)
class SnowflakeConfig:
    account: str
    user: str
    private_key_path: Path
    role: str
    warehouse: str
    database: str
    schema: str


def get_snowflake_config() -> SnowflakeConfig:
    return SnowflakeConfig(
        account=_require("SNOWFLAKE_ACCOUNT"),
        user=_require("SNOWFLAKE_USER"),
        private_key_path=Path(_require("SNOWFLAKE_PRIVATE_KEY_PATH")).expanduser(),
        role=_require("SNOWFLAKE_ROLE"),
        warehouse=_require("SNOWFLAKE_WAREHOUSE"),
        database=_require("SNOWFLAKE_DATABASE"),
        schema=_require("SNOWFLAKE_SCHEMA"),
    )
