select
    order_id,
    customer_id,
    cast(ordered_at as date) as order_date,
    ordered_at,
    order_amount,
    order_status,
    order_status = 'completed' as is_completed,
    updated_at
from {{ ref('stg_orders') }}
