select
    customer_id,
    name as customer_name,
    email,
    is_deleted,
    _hard_deleted_at is not null as is_hard_deleted,
    created_at,
    updated_at
from {{ source('raw', 'customers') }}
