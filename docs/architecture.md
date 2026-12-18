# Architecture

A production-inspired portfolio pipeline that moves customer and order changes from
PostgreSQL to Snowflake, models them with dbt, and orchestrates everything with Airflow.

```mermaid
flowchart LR
    subgraph SRC["Source"]
        PG[("PostgreSQL<br/>customers, orders,<br/>customer_change_events")]
    end
    subgraph ING["Python ingestion"]
        EX["extract.py<br/>watermark + 5 min lookback"]
        LD["load.py<br/>one transaction"]
    end
    subgraph SF["Snowflake"]
        LAND["RAW landing tables"]
        RAW["RAW current state<br/>customers, orders"]
        CTRL[("pipeline_control<br/>watermarks")]
        STG["dbt staging views"]
        MART["dbt marts<br/>dim_customers, fact_orders"]
    end
    PBI["Power BI"]
    AF["Airflow DAG<br/>daily schedule"]

    PG --> EX --> LD --> LAND --> RAW
    LD --> CTRL
    CTRL -.-> EX
    RAW --> STG --> MART --> PBI
    AF -.-> EX
    AF -.-> STG
```

## How one run works

1. **Read the bookmarks.** The pipeline reads each source's watermark from `pipeline_control`.
2. **Extract.** It selects rows changed since the watermark (minus a 5-minute lookback) up to a fixed upper bound, plus new delete events.
3. **Land.** The batch is loaded into empty landing tables inside a single Snowflake transaction.
4. **MERGE.** Customers and orders are upserted into the RAW tables. A row is updated only if the incoming `updated_at` is newer, so reruns change nothing.
5. **Deletes.** Customers in the delete-event batch are marked deleted, not removed.
6. **Move the bookmarks.** The watermarks are updated in the same transaction, then it commits. A failure rolls everything back.
7. **Transform and test.** dbt builds staging views and the star schema, then runs 12 data tests.

## Components

| Component | Role |
|---|---|
| PostgreSQL | Source system, with triggers that maintain `updated_at` and record deletes |
| Python (`src/`) | Extraction, transactional load, logging, exit codes |
| Snowflake | Warehouse: `raw` for ingested data, `analytics` for dbt output |
| dbt | Staging views, `dim_customers`, `fact_orders`, data quality tests |
| Airflow | Daily DAG: ingest, then `dbt run`, then `dbt test` |
| Power BI | Reporting on the `analytics` schema through a read-only role |

## Simulated CDC, not log-based CDC

Inserts and updates are found with a timestamp watermark. Hard deletes are captured by a
PostgreSQL trigger that writes the deleted ID into `customer_change_events`. This
**imitates** change data capture, but it is not equivalent to production CDC tools such as
Debezium, which read the database transaction log. The trigger adds work to every delete,
cannot see `TRUNCATE`, and only covers what we chose to record.
