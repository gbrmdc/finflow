SELECT

    customer_id,

    customer_name,

    country,

    created_at AS customer_since

FROM {{ ref('stg_customers') }}
