MERGE INTO customers AS t
USING (
    SELECT customer_id, name, email, is_deleted, created_at, updated_at
    FROM customers_landing
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY customer_id ORDER BY updated_at DESC
    ) = 1
) AS s
ON t.customer_id = s.customer_id
WHEN MATCHED AND s.updated_at > t.updated_at THEN UPDATE SET
    name = s.name,
    email = s.email,
    is_deleted = s.is_deleted,
    updated_at = s.updated_at,
    _loaded_at = CURRENT_TIMESTAMP()
WHEN NOT MATCHED THEN INSERT
    (customer_id, name, email, is_deleted, created_at, updated_at)
VALUES
    (s.customer_id, s.name, s.email, s.is_deleted, s.created_at, s.updated_at)
