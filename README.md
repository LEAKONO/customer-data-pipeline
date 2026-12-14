# Customer Data Pipeline

A production-inspired portfolio project: incremental ingestion, change
processing and analytics for e-commerce customer and order data.

**Status:** in progress

## Planned flow

PostgreSQL → Python → Snowflake → dbt → Power BI, orchestrated by Airflow

## What it will demonstrate

- Full and incremental loads using watermarks
- Upserts with Snowflake `MERGE`
- Soft and hard delete handling
- Safe reruns (idempotency)
- Data quality tests with dbt

## Limitation

Hard deletes are captured with a trigger-based change events table. This
simulates CDC; it is not log-based CDC.