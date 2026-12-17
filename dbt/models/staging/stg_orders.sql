select
    order_id,
    customer_id,
    amount as order_amount,
    status as order_status,
    created_at as ordered_at,
    updated_at
from {{ source('raw', 'orders') }}
