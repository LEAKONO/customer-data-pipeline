UPDATE customers AS t
SET is_deleted = TRUE,
    _hard_deleted_at = e.changed_at,
    _loaded_at = CURRENT_TIMESTAMP()
FROM customer_change_events_landing AS e
WHERE t.customer_id = e.customer_id
  AND e.operation = 'DELETE'
  AND t._hard_deleted_at IS NULL
