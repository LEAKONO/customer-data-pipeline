MERGE INTO orders AS t
USING (
    SELECT order_id, customer_id, amount, status, created_at, updated_at
    FROM orders_landing
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY order_id ORDER BY updated_at DESC
    ) = 1
) AS s
ON t.order_id = s.order_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET
    customer_id = s.customer_id,
    amount = s.amount,
    status = s.status,
    updated_at = s.updated_at,
    _loaded_at = CURRENT_TIMESTAMP()
WHEN NOT MATCHED THEN INSERT
    (order_id, customer_id, amount, status, created_at, updated_at)
VALUES
    (s.order_id, s.customer_id, s.amount, s.status, s.created_at, s.updated_at)
