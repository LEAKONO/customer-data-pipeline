USE ROLE pipeline_role;
USE WAREHOUSE pipeline_wh;
USE SCHEMA ecommerce_dw.raw;

CREATE TABLE IF NOT EXISTS pipeline_control (
    source_name  VARCHAR NOT NULL,
    watermark_ts TIMESTAMP_TZ,
    watermark_id NUMBER,
    last_run_at  TIMESTAMP_TZ,
    last_status  VARCHAR,
    PRIMARY KEY (source_name)
);

MERGE INTO pipeline_control AS t
USING (
    SELECT column1 AS source_name
    FROM VALUES ('customers'), ('orders'), ('customer_change_events')
) AS s
ON t.source_name = s.source_name
WHEN NOT MATCHED THEN INSERT (source_name, watermark_ts, watermark_id)
VALUES (s.source_name, '1970-01-01T00:00:00+00:00'::TIMESTAMP_TZ, 0);

CREATE TRANSIENT TABLE IF NOT EXISTS customers_landing (
    customer_id NUMBER,
    name        VARCHAR,
    email       VARCHAR,
    is_deleted  BOOLEAN,
    created_at  TIMESTAMP_TZ,
    updated_at  TIMESTAMP_TZ
);

CREATE TRANSIENT TABLE IF NOT EXISTS orders_landing (
    order_id    NUMBER,
    customer_id NUMBER,
    amount      NUMBER(10,2),
    status      VARCHAR,
    created_at  TIMESTAMP_TZ,
    updated_at  TIMESTAMP_TZ
);

CREATE TRANSIENT TABLE IF NOT EXISTS customer_change_events_landing (
    event_id    NUMBER,
    customer_id NUMBER,
    operation   VARCHAR,
    changed_at  TIMESTAMP_TZ
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id      NUMBER NOT NULL,
    name             VARCHAR,
    email            VARCHAR,
    is_deleted       BOOLEAN,
    created_at       TIMESTAMP_TZ,
    updated_at       TIMESTAMP_TZ,
    _hard_deleted_at TIMESTAMP_TZ,
    _loaded_at       TIMESTAMP_TZ DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (customer_id)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id    NUMBER NOT NULL,
    customer_id NUMBER,
    amount      NUMBER(10,2),
    status      VARCHAR,
    created_at  TIMESTAMP_TZ,
    updated_at  TIMESTAMP_TZ,
    _loaded_at  TIMESTAMP_TZ DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (order_id)
);