select
    customer_id,
    customer_name,
    email,
    not is_deleted as is_active,
    case
        when is_hard_deleted then 'hard'
        when is_deleted then 'soft'
        else 'none'
    end as deletion_type,
    created_at,
    updated_at
from {{ ref('stg_customers') }}
